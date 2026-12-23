#include "routes.h"

#include <algorithm>
#include <cmath>
#include <queue>

using namespace godot;

void Routes::_bind_methods() {
    ClassDB::bind_method(D_METHOD("set_bridge", "center", "reach"), &Routes::set_bridge);
    ClassDB::bind_method(D_METHOD("set_bridge_sections", "mask"), &Routes::set_bridge_sections);
    ClassDB::bind_method(D_METHOD("set_walkways", "cells"), &Routes::set_walkways);
    ClassDB::bind_method(D_METHOD("set_brush", "center", "radius", "add"), &Routes::set_brush);
    ClassDB::bind_method(D_METHOD("set_lanes", "lanes"), &Routes::set_lanes);
    ClassDB::bind_method(D_METHOD("rebuild", "land", "obstacles", "bridge"), &Routes::rebuild);
    ClassDB::bind_method(D_METHOD("on_road", "pos"), &Routes::on_road);
    ClassDB::bind_method(D_METHOD("step", "pos"), &Routes::step);
    ClassDB::bind_method(D_METHOD("path", "pos"), &Routes::path);
}

// Timber decks cover a tiny fraction of the map and only change on construction
// or loss of a bank. Keep the lookup independent of the obstacle indices.
void Routes::set_walkways(PackedVector3Array cells) {
    walkways.clear();
    if (cells.is_empty()) return;
    walkways.resize(N*N, -100.f);
    for (int i = 0; i < cells.size(); ++i) {
        const Vector3 p = cells[i];
        const int x = int(std::round(p.x)) + ORIGIN, z = int(std::round(p.z)) + ORIGIN;
        if (x >= 0 && x < N && z >= 0 && z < N) walkways[z*N+x] = p.y;
    }
}

// Bake the centre lines of the roads once. A shortcut across the grass is allowed,
// but a diversion along the smooth road costs less time.
void Routes::set_lanes(Array lanes) {
    road_cost.fill(168);
    flow.fill(Vector2());
    std::vector<float> nearest(N*N, 6.f);
    for (int l = 0; l < lanes.size(); ++l) {
        const PackedVector2Array lane = lanes[l];
        for (int i = 1; i < lane.size(); ++i) {
            const Vector2 a = lane[i-1], b = lane[i];
            const int x0 = int(std::round(b.x)) + ORIGIN, z0 = int(std::round(b.y)) + ORIGIN;
            for (int z = std::max(0,z0-6); z <= std::min(N-1,z0+6); ++z) {
                for (int x = std::max(0,x0-6); x <= std::min(N-1,x0+6); ++x) {
                    const int col = z*N + x;
                    const Vector2 p(x-ORIGIN, z-ORIGIN);
                    const Vector2 ab = b-a;
                    const float t = std::clamp((p-a).dot(ab) / ab.length_squared(), 0.f, 1.f);
                    const float d = p.distance_to(a + ab*t);
                    if (d >= nearest[col]) continue;
                    nearest[col] = d;
                    const float verge = std::max(0.f, d - 2.2f);
                    road_cost[col] = uint8_t(std::min(168.f, 2*d*d + 24*verge*verge));
                    // Lanes are listed from the bowl to the rim.
                    flow[col] = d < 3.2f ? (a-b).normalized() : Vector2();
                }
            }
        }
    }
}

void Routes::set_bridge(Vector3 center, int reach) {
    bridge_center = center;
    bridge_reach = reach;
}

void Routes::set_brush(Vector3 center, float radius, bool add) {
    brush_position = center;
    brush_radius = radius;
    brush_add = add;
}

int Routes::column(Vector3 pos) const {
    return std::clamp(int(std::round(pos.x)) + ORIGIN, 0, N - 1)
         + std::clamp(int(std::round(pos.z)) + ORIGIN, 0, N - 1) * N;
}

int Routes::near_node(Vector3 pos) const {
    const int col = column(pos);
    int best = first[col];
    for (int i = best + 1; i < first[col + 1]; ++i) {
        if (std::abs(nodes[i].pos.y - pos.y) < std::abs(nodes[best].pos.y - pos.y)) best = i;
    }
    return best;
}

void Routes::rebuild(Ref<Voxels> land, PackedVector3Array obstacles, bool bridge) {
    ERR_FAIL_COND(land.is_null() || obstacles.size() % 2);
    if (brush_radius > 0) {
        // Reuse storage between previews. Running the real edit on an isolated
        // snapshot also predicts collapse when a player cuts the last support.
        if (preview.is_null()) preview.instantiate();
        preview->copy_field(*land.ptr());
        preview->edit(brush_position, brush_radius, brush_add, false);
        land = preview;
        brush_radius = 0;
    }
    nodes.clear();
    nodes.reserve(N * N + 128);
    for (int col = 0; col < N * N; ++col) {
        first[col] = int(nodes.size());
        const int x = col % N - ORIGIN, z = col / N - ORIGIN;
        // Interpolate density crossings directly on the half-metre sample lattice.
        const int u = Voxels::ORIGIN + x * 2, v = Voxels::ORIGIN + z * 2;
        float floor = -Voxels::DEPTH;
        int prev = land->density(u, 0, v);
        for (int i = 1; i < Voxels::H; ++i) {
            int value = land->density(u, i, v);
            if ((prev >= 0) != (value >= 0)) {
                float y = (i - 1 + float(prev) / (prev - value)) * 0.5f - Voxels::DEPTH;
                if (prev >= 0) floor = y;
                else if (y - floor >= 1.65f) nodes.push_back({Vector3(x, floor, z), y});
            }
            prev = value;
        }
        // The landings on both banks stay in place when individual strips fall.
        const int along = x - int(bridge_center.x), deck = int(bridge_center.y);
        if (bridge && std::abs(along) <= bridge_reach && std::abs(z - int(bridge_center.z)) <= 2 &&
                (std::abs(along) == bridge_reach || (bridge_sections & (1 << (along + bridge_reach-1))))) {
            if (floor + 1.65f <= deck-1) nodes.push_back({Vector3(x, floor, z), float(deck-1)});
            floor = std::max(floor, float(deck));
        }
        if (!walkways.empty() && walkways[col] > floor) {
            const float top = walkways[col];
            if (floor + 1.65f <= top-.28f) nodes.push_back({Vector3(x, floor, z), top-.28f});
            floor = top;
        }
        nodes.push_back({Vector3(x, floor, z), 100});
    }
    first[N*N] = int(nodes.size());
    // Each pair is a centre and half extents. Only mark nodes inside this volume.
    for (int i = 0; i < obstacles.size(); i += 2) {
        Vector3 p = obstacles[i], r = obstacles[i+1] + Vector3(.35f, 0, .35f);
        for (int z = std::max(-ORIGIN, int(ceil(p.z - r.z))); z <= std::min(float(ORIGIN), p.z + r.z); z++) {
            for (int x = std::max(-ORIGIN, int(ceil(p.x - r.x))); x <= std::min(float(ORIGIN), p.x + r.x); x++) {
                int col = (z + ORIGIN) * N + x + ORIGIN;
                for (int j = first[col]; j < first[col + 1]; j++) {
                    if (nodes[j].pos.y < p.y + r.y && nodes[j].pos.y + 1.65f > p.y - r.y)
                        nodes[j].block = i / 2;
                }
            }
        }
    }

    // Work always dominates distance, even for a maze spanning the whole map.
    using Entry = std::pair<int64_t, int>;
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> queue;
    int goal = near_node(Vector3());
    nodes[goal].cost = 0;
    queue.emplace(0, goal);
    while (!queue.empty()) {
        auto [cost, index] = queue.top();
        queue.pop();
        const auto &to = nodes[index];
        if (to.cost != cost) continue;
        int x = int(to.pos.x) + ORIGIN, z = int(to.pos.z) + ORIGIN;
        for (int d : {-1, 1, -N, N}) {
            if ((d == -1 && x == 0) || (d == 1 && x == N-1)) continue;
            int col = z*N + x + d;
            if (col < 0 || col >= N*N) continue;
            for (int j = first[col]; j < first[col+1]; ++j) {
                auto &from = nodes[j];
                if (from.cost <= cost) continue;
                float rise = to.pos.y - from.pos.y;
                // Don't route through a roof while the same passage continues
                // on the next column. Dig a ramp from the end of the passage.
                if (from.ceiling <= to.pos.y && index>first[z*N+x] && nodes[index-1].pos.y<from.ceiling) continue;
                if (to.ceiling <= from.pos.y && j>first[col] && nodes[j-1].pos.y<to.ceiling) continue;
                float headroom = std::min(from.ceiling, to.ceiling) - std::max(from.pos.y, to.pos.y);
                int work = std::max(0, int(ceil((std::abs(rise) - .88f)*4)));
                if (headroom < 1.65f) work += int(ceil((1.65f-headroom)*4));
                // The one-metre graph must not step across a half-metre wall
                // or through a roof between the graph nodes.
                int mx = Voxels::ORIGIN + int(from.pos.x + to.pos.x);
                int mz = Voxels::ORIGIN + int(from.pos.z + to.pos.z);
                int feet = int(std::ceil(Voxels::DEPTH*2 + from.pos.y + to.pos.y + 1.15f));
                for (int y = feet; y <= std::min(feet+2, Voxels::H-1); ++y) {
                    if (land->density(mx,y,mz) >= 0) ++work;
                }
                if (to.block >= 0) work += 8;
                int64_t total = cost + (int64_t(work) << 32) + 10 + road_cost[col] + int(4*std::abs(rise));
                if (total >= from.cost) continue;
                from.cost = total;
                from.next = index;
                from.work = work;
                queue.emplace(total, j);
            }
        }
    }
}

bool Routes::on_road(Vector3 pos) const {
    return road_cost[column(pos)] < 72;
}

// On an open road everyone keeps to their own side of it instead of queuing up on its
// centre line. That holds while the cells ahead are level and free, and while the goal is
// as close from there as the direct walk promises. A longer way means something thin is
// in between, a wall or a ditch, and then the graph knows the way round.
// Two rules keep walkers from pacing up and down: every cell on the way is closer to the
// goal than this one, and the road does not lead back against the graph's next step. Below
// 135 degrees between the two, all steps from this cell share a direction out of it.
bool Routes::open_road(int index, Vector3 pos, Vector3 &ahead) const {
    const auto &from = nodes[index];
    const int col = column(from.pos);
    if (flow[col] == Vector2()) return false;
    const Vector3 next = nodes[from.next].pos - from.pos;
    if (flow[col].dot(Vector2(next.x, next.z)) < -.5f) return false;
    ahead = pos + Vector3(flow[col].x, 0, flow[col].y) * 1.5f;
    ahead.y = from.pos.y;
    const int goal = column(ahead);
    if (goal == col) return false;
    const int x0 = col % N, z0 = col / N, x1 = goal % N, z1 = goal / N;
    const int sx = x1 < x0 ? -1 : 1, sz = z1 < z0 ? -1 : 1;
    int64_t walk[2] = {0, 0}; // First along x, first along z.
    for (int z = z0; z != z1+sz; z += sz) {
        for (int x = x0; x != x1+sx; x += sx) {
            const int cell = z*N + x;
            const auto &node = nodes[near_node(Vector3(x-ORIGIN, from.pos.y, z-ORIGIN))];
            if (node.block >= 0 || std::abs(node.pos.y - from.pos.y) > .7f) return false;
            if (cell != col && node.cost >= from.cost) return false;
            if (cell == goal) {
                ahead.y = node.pos.y;
                continue;
            }
            if (z == z0 || x == x1) walk[0] += 10 + road_cost[cell];
            if (x == x0 || z == z1) walk[1] += 10 + road_cost[cell];
        }
    }
    const auto &to = nodes[near_node(ahead)];
    return from.cost - to.cost <= std::max(walk[0], walk[1]) + 6;
}

// w = 0 for walking, -1 for digging, or the one-based index of an obstruction.
Vector4 Routes::step(Vector3 pos) const {
    ERR_FAIL_COND_V(nodes.empty(), Vector4());
    const int index = near_node(pos);
    const auto &from = nodes[index];
    if (from.next < 0) return Vector4();
    const auto &to = nodes[from.next];
    Vector3 ahead;
    if (!from.work && open_road(index, pos, ahead)) return Vector4(ahead.x, ahead.y, ahead.z, 0);
    return Vector4(to.pos.x, to.pos.y, to.pos.z, to.block >= 0 ? to.block + 1 : (from.work ? -1 : 0));
}

PackedVector3Array Routes::path(Vector3 pos) const {
    PackedVector3Array points;
    ERR_FAIL_COND_V(nodes.empty(), points);
    for (int i = near_node(pos); i >= 0; i = nodes[i].next) {
        points.push_back(nodes[i].pos);
        if (nodes[i].work) break;
    }
    return points;
}
