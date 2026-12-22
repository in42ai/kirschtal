#include "voxels.h"
#include <godot_cpp/classes/mesh.hpp>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstring>
#include <limits>
#include <map>
#include <thread>

using namespace godot;

void Voxels::_bind_methods() {
    ClassDB::bind_method(D_METHOD("setup", "seed"), &Voxels::setup);
    ClassDB::bind_method(D_METHOD("water_distance", "x", "z"), &Voxels::water_distance);
    ClassDB::bind_method(D_METHOD("water_mask"), &Voxels::water_mask);
    ClassDB::bind_method(D_METHOD("in_water", "x", "z"), &Voxels::in_water);
    ClassDB::bind_method(D_METHOD("ballistic_hits", "origin", "velocities", "gravity"), &Voxels::ballistic_hits);
    ClassDB::bind_method(D_METHOD("height_at", "x", "z"), &Voxels::height_at);
    ClassDB::bind_method(D_METHOD("floor_at", "x", "y", "z"), &Voxels::floor_at);
    ClassDB::bind_method(D_METHOD("layers_at", "x", "z"), &Voxels::layers_at);
    ClassDB::bind_method(D_METHOD("edit", "center", "radius", "add", "preview"), &Voxels::edit);
    ClassDB::bind_method(D_METHOD("detached_pieces"), &Voxels::detached_pieces);
    ClassDB::bind_method(D_METHOD("unstable", "center", "radius", "supports"), &Voxels::unstable);
    ClassDB::bind_method(D_METHOD("collapse", "at", "supports"), &Voxels::collapse);
    ClassDB::bind_method(D_METHOD("changed_radius"), &Voxels::changed_radius);
    ClassDB::bind_method(D_METHOD("remesh"), &Voxels::remesh);
    ClassDB::bind_method(D_METHOD("section_hashes"), &Voxels::section_hashes);
    ClassDB::bind_method(D_METHOD("read_section", "id"), &Voxels::read_section);
    ClassDB::bind_method(D_METHOD("write_section", "id", "data"), &Voxels::write_section);
}

namespace {

double ramp(double a, double b, double x) {
    double t = std::clamp((x - a) / (b - a), 0.0, 1.0);
    return t * t * (3 - 2 * t);
}

double hillside(double x, double z, uint32_t seed) {
    const double north = -z;
    const double r = std::sqrt(x*x + z*z);
    const double bank = ramp(3.8, 8.6, std::abs(x));
    const double gorge = 1.5 * ramp(12, 30, north) + 10 * ramp(30, 65, north);
    const double village = ramp(12, 20, -x);
    const double pass = 9 * ramp(8 + 10*village, 27 + 8*village, north)
                      + 21 * ramp(33, 64, north);
    const double bridge = ramp(24, 28, north) * (1 - ramp(32, 36, north))
                        * (1 - ramp(12, 21, std::abs(x)));
    const double orchards = 2.4 * ramp(12, 28, x) + 2.2 * ramp(27, 38, x)
                          + 3.8 * ramp(42, 56, x);
    const double meadows = 0.6 * ramp(12, 26, -x) + 2.5 * ramp(10, 52, z)
                         + 3.2 * ramp(46, 64, r);
    // Seeded folds vanish at the festival lawn, gorge floor and bridge approaches.
    double variation = 0;
    for (int scale : {16, 8, 4}) {
        // Anchor the noise to the original valley, including across its western
        // and northern boundaries where the sample coordinates turn negative.
        double sx = (x + 64) / scale, sz = (z + 64) / scale;
        int u = int(std::floor(sx)), v = int(std::floor(sz));
        auto sample = [=](int a, int b) {
            uint32_t h = seed ^ (a * 0x9e3779b9u) ^ (b * 0x85ebca6bu) ^ (scale * 0xc2b2ae35u);
            h ^= h >> 16;
            h *= 0x7feb352du;
            h ^= h >> 15;
            return (int(h & 65535) - 32768) / 32768.0;
        };
        double s = ramp(u, u + 1, sx), t = ramp(v, v + 1, sz);
        variation += scale * ((1-t) * ((1-s) * sample(u,v) + s * sample(u+1,v))
                                + t * ((1-s) * sample(u,v+1) + s * sample(u+1,v+1))) / 20;
    }
    const double folds = variation * (0.32 + ramp(4, 36, x) + ramp(30, 55, north));
    double foothills = pass + (orchards + meadows + folds) * (1-bridge)
                           * (1-ramp(24, 60, north));
    // Offset shoulders keep the summit silhouette irregular. Leave the
    // descending switchbacks and bridge landings clear.
    foothills -= (3.2 + 3.6 * std::sin(x*0.19) + 1.8*variation) * ramp(37,61,north);
    foothills += 4.0 * ramp(31,53,std::abs(x)) * ramp(17,35,north) * (1-ramp(35,47,north));
    double lookout = ramp(6,2.4,std::hypot(x-37,north-20));
    foothills += (10.4-foothills)*lookout;
    // Keep the original slopes, then ease into broad hills and a lower ridge.
    double edge = std::max(std::abs(x), std::abs(z));
    double rim = ramp(64, 80, edge) * (1-ramp(28, 54, north)) * (2.4 + 1.6*variation);
    double hills = 2.6 + 1.55*std::sin(.12*x + .04*z) + 1.2*std::cos(.114*z - .05*x);
    rim += ramp(80, Voxels::HALF_SIZE, edge) * (1-ramp(28, 54, north)) * hills;
    rim -= ramp(80, Voxels::HALF_SIZE, north) * (2.3 + 1.6*std::sin(.13*x + .07*z));
    return ((1-bank) * (gorge + meadows * (1-ramp(0, 17, north))) + bank * foothills)
             * ramp(12, 22, r) + rim;
}

constexpr float sky = std::numeric_limits<float>::infinity();

struct Column {
    int ix, iz;
    float tx, tz;
    Column(float x, float z) {
        x = std::clamp(x * 2 + Voxels::ORIGIN, 0.f, float(Voxels::W - 1));
        z = std::clamp(z * 2 + Voxels::ORIGIN, 0.f, float(Voxels::W - 1));
        ix = std::min(int(x), Voxels::W - 2);
        iz = std::min(int(z), Voxels::W - 2);
        tx = x - ix;
        tz = z - iz;
    }
    float at(const Voxels &v, int y) const {
        auto row = [&](int z) { return (1-tx) * v.density(ix,y,z) + tx * v.density(ix+1,y,z); };
        return (1-tz) * row(iz) + tz * row(iz+1);
    }
};

float crossing(int y, float lower, float upper) {
    return 0.5f * (y + lower / (lower - upper)) - 10;
}

} // namespace

// The original bank is shared by terrain generation and shoreline decoration.
// Negative distances are inside the lake or the creek feeding it from the east.
float Voxels::water_distance(float x, float z) const {
    double u = (x - 26) / 15., v = (z - 33) / 12.;
    double len = std::hypot(u, v);
    double lake = (len - 1) * (12. + 3. * u*u / (len*len + .06));
    lake += .52 * std::sin(.46*x + .18*z) + .38 * std::sin(.65*z - .12*x);
    constexpr double bends[][2] = {{36,33}, {40,33.5}, {50,33.5}, {53,32.8},
                                    {56.5,29.8}, {59,29.4}, {63,31}, {68,31.8},
                                    {73,32.2}, {79,31}, {84,31.8}, {90,32.6},
                                    {96,36.4}, {101,35.7}, {107,31.6}, {111,31}, {116,31.8}};
    double creek2 = 1e9;
    for (size_t i = 1; i < std::size(bends); ++i) {
        double dx = bends[i][0] - bends[i-1][0], dz = bends[i][1] - bends[i-1][1];
        double px = x - bends[i-1][0], pz = z - bends[i-1][1];
        double t = std::clamp((px*dx + pz*dz) / (dx*dx + dz*dz), 0., 1.);
        px -= t*dx;
        pz -= t*dz;
        creek2 = std::min(creek2, px*px + pz*pz);
    }
    double creek = std::sqrt(creek2) - 4.1;
    double blend = std::max(0., 1.8-std::abs(lake-creek));
    return float(std::min(lake,creek) - blend*blend/7.2);
}

// Sample the bilinear density at each half-metre cell centre. A dry pit stays
// dry until an actual opening at the waterline connects it to the spring.
void Voxels::refresh_water() {
    if (!water.is_empty()) return;
    constexpr int n = W-1;
    water.resize(n*n);
    water.fill(0);
    uint8_t *mask = water.ptrw();
    std::vector<int> queue;
    queue.reserve(5120);
    auto visit = [&](int x, int z) {
        int cell = z*n + x;
        if (x < 0 || z < 0 || x >= n || z >= n || mask[cell]) return;
        int solid = density(x,WATER_Y,z) + density(x+1,WATER_Y,z)
                  + density(x,WATER_Y,z+1) + density(x+1,WATER_Y,z+1);
        if (solid >= 0) return;
        mask[cell] = 255;
        queue.push_back(cell);
    };
    visit(ORIGIN + 2 * (HALF_SIZE - 1), ORIGIN + 2 * 31);
    for (size_t i = 0; i < queue.size(); ++i) {
        int x = queue[i] % n, z = queue[i] / n;
        visit(x-1,z);
        visit(x+1,z);
        visit(x,z-1);
        visit(x,z+1);
    }
}

PackedByteArray Voxels::water_mask() {
    refresh_water();
    return water;
}

bool Voxels::in_water(float x, float z) {
    if (std::abs(x) > HALF_SIZE || std::abs(z) > HALF_SIZE) return false;
    refresh_water();
    int ix = std::min(int(x*2+ORIGIN), W-2), iz = std::min(int(z*2+ORIGIN), W-2);
    return water.ptr()[iz * (W-1) + ix] != 0;
}

// Trace the analytic arcs against the current density field, including roofs
// and tunnel walls. One local-space normal and flight time per launch velocity.
PackedVector4Array Voxels::ballistic_hits(Vector3 origin, const PackedVector3Array &velocities, float gravity) {
    PackedVector4Array result;
    ERR_FAIL_COND_V(field.empty() || !(gravity > 0) || !std::isfinite(gravity), result);
    if (velocities.is_empty()) return result;
    const int count = velocities.size();
    result.resize(count);
    result.fill(Vector4(0,0,0,-1));
    if (!origin.is_finite() || std::abs(origin.x) > HALF_SIZE || std::abs(origin.z) > HALF_SIZE ||
            origin.y < -10) return result;

    auto sample = [&](Vector3 p) {
        Column c(p.x,p.z);
        float y = std::clamp((p.y+10)*2, 0.f, float(H-1));
        int i = std::min(int(y), H-2);
        float lo = c.at(*this,i), hi = c.at(*this,i+1);
        return lo + (y-i)*(hi-lo);
    };
    auto contact = [&](Vector3 p, float time) {
        // The density increases inwards. Centre the gradient across cell seams.
        const Vector3 x(.02f,0,0), y(0,.02f,0), z(0,0,.02f);
        Vector3 n(sample(p-x)-sample(p+x), sample(p-y)-sample(p+y), sample(p-z)-sample(p+z));
        n.normalize();
        return Vector4(n.x,n.y,n.z,time);
    };
    if (sample(origin) > 0) {
        result.fill(contact(origin,0));
        return result;
    }

    constexpr float water_level = WATER_Y*.5f - 10;
    constexpr float stride = .16f;
    const float acceleration = std::sqrt(.5f*gravity*stride);
    const Vector3 *speeds = velocities.ptr();
    Vector4 *hits = result.ptrw();
    for (int i = 0; i < count; ++i) {
        const Vector3 v = speeds[i];
        if (!v.is_finite()) continue;
        auto position = [&](float t) {
            return Vector3(origin.x + v.x*t, origin.y + t*(v.y-.5f*gravity*t), origin.z + v.z*t);
        };
        auto descent = [&](float y) {
            return (v.y + std::sqrt(v.y*v.y + 2*gravity*(origin.y-y))) / gravity;
        };
        float end = descent(-10);
        for (int axis : {0,2}) {
            if (v[axis] != 0) {
                float edge = v[axis] > 0 ? HALF_SIZE : -HALF_SIZE;
                end = std::min(end, (edge-origin[axis])/v[axis]);
            }
        }
        // Never intercept a submerged launch at the water surface.
        if (origin.y >= water_level) {
            float t = descent(water_level);
            Vector3 p = position(t);
            if (t <= end && in_water(p.x,p.z)) {
                hits[i] = Vector4(0,1,0,t);
                end = t;
            }
        }
        const float lateral = std::max(std::abs(v.x),std::abs(v.z));
        float t = 0;
        while (t < end) {
            // Bound displacement on every axis even at the apex of the arc.
            float speed = std::max(lateral, std::abs(v.y-gravity*t) + acceleration);
            float next = std::min(end, t + stride/speed);
            if (next <= t) break; // No representable time increment.
            if (sample(position(next)) >= 0) {
                for (int j = 0; j < 10; ++j) {
                    float mid = (t+next)*.5f;
                    if (sample(position(mid)) >= 0) next = mid;
                    else t = mid;
                }
                hits[i] = contact(position(next),next);
                break;
            }
            t = next;
        }
    }
    return result;
}

void Voxels::setup(int64_t seed) {
    water.clear();
    pieces = Array();
    field.resize(W * W * H);
    ground.resize(W * W);
    supported.resize(W * W);
    visited.resize(field.size());
    for (int z = 0; z < W; ++z) {
        for (int x = 0; x < W; ++x) {
            int column = z * W + x;
            double wx = x * .5 - HALF_SIZE, wz = z * .5 - HALF_SIZE;
            double height = hillside(wx, wz, seed);
            if (wz > 7 && wx > -4) {
                double d = water_distance(wx,wz);
                if (d < 0) {
                    double slope = .14 + .07 * ramp(36,43,wx);
                    height = -1 + 5 * std::tanh(slope*d) - .32 * ramp(5,11,-d);
                } else {
                    // A gentle beach leads to steeper eastern foothills.
                    double bank = -1 + .34*d;
                    double slope = 1 - ramp(2,11+10*ramp(32,56,wx),d);
                    height += (bank-height) * slope * ramp(7,12,wz);
                    double mill = ramp(6,3,std::abs(wx-47)) * ramp(5,2.5,std::abs(wz-26.5));
                    height += mill * (-1 + 1.3 * std::min(d/1.15,1.) - height);
                }
            }
            int h = int(std::round(height * 1000));
            ground[column] = h;
            supported[column] = (h + 10000) / 500;
            for (int y = 0; y < H; ++y) {
                field[column * H + y] = std::clamp(h + 10000 - y * 500, -32767, 32767);
            }
        }
    }
    dirty_mesh.set();
    dirty_hash.set();
}

void Voxels::copy_field(const Voxels &source) {
    water.clear();
    field = source.field;
    ground = source.ground;
    supported = source.supported;
    visited.resize(field.size());
    dirty_mesh.set();
    dirty_hash.set();
}

float Voxels::height_at(float x, float z) const {
    return floor_at(x, sky, z);
}

float Voxels::floor_at(float x, float y, float z) const {
    Column c(x, z);
    int top = int(std::clamp((y + 10) * 2, 0.f, float(H - 2)));
    float high = c.at(*this, top + 1);
    for (int i = top; i >= 0; --i) {
        float low = c.at(*this, i);
        if (low >= 0 && high < 0) {
            float floor = crossing(i, low, high);
            if (floor <= y) return floor;
        }
        high = low;
    }
    return -sky;
}

PackedFloat32Array Voxels::layers_at(float x, float z) const {
    PackedFloat32Array result;
    Column c(x, z);
    float low = c.at(*this, 0);
    for (int i = 1; i < H; ++i) {
        float high = c.at(*this, i);
        if ((low >= 0) != (high >= 0)) result.push_back(crossing(i-1, low, high));
        low = high;
    }
    result.push_back(sky);
    return result;
}

void Voxels::mark(int x, int z) {
    // A density sample affects eight dual vertices and the adjoining edge faces.
    auto chunk = [](int v) { return std::clamp(v / PATCH, 0, ROW-1); };
    dirty_hash.set(chunk(z)/2 * SIDE + chunk(x)/2);
    for (int cz = chunk(z-1); cz <= chunk(z+1); ++cz) {
        for (int cx = chunk(x-1); cx <= chunk(x+1); ++cx) {
            dirty_mesh.set(cz * ROW + cx);
        }
    }
}

void Voxels::update_support(int column) {
    int y = 1;
    while (y < H && field[column*H + y] >= 0) ++y;
    supported[column] = y - 1;
}

// y is the first solid sample above a void. Thicker roofs can span further
// between walls. A fracture may propagate out toward a wall, but stops at a post.
int Voxels::loose_top(int x, int y, int z, const PackedVector3Array &supports, bool edge) const {
    const int16_t *d = &field[index(x,0,z)];
    if (y < 3 || d[y] < 0 || d[y-1] >= 0 || d[y-2] >= 0) return -1;
    int top = y;
    while (d[top+1] >= 0) ++top;
    float underside = crossing(y-1,d[y-1],d[y]);
    float thickness = crossing(top,d[top],d[top+1]) - underside;
    if (thickness > 2.f) return -1;
    float reach = 1.2f + 1.25f * thickness;
    for (Vector3 post : supports) {
        float dx = post.x - (x*.5f-HALF_SIZE), dz = post.z - (z*.5f-HALF_SIZE);
        if (dx*dx + dz*dz > reach*reach || std::abs(post.y-underside) > 1.5f) continue;
        // Check the actual contact at the post, even on a sloped ceiling.
        Column c(post.x,post.z);
        for (int i = y-2; i <= std::min(H-1,y+2); ++i) {
            float lo = c.at(*this,i-1), hi = c.at(*this,i);
            if (lo < 0 && hi >= 0 && std::abs(post.y-crossing(i-1,lo,hi)) <= .6f) return -1;
        }
    }
    float span = reach * (edge ? 1.2f : 2.f); // metres to half-metre samples
    int r = int(span);
    for (int v = std::max(0,z-r); v <= std::min(W-1,z+r); ++v) {
        for (int u = std::max(0,x-r); u <= std::min(W-1,x+r); ++u) {
            if ((u-x)*(u-x)+(v-z)*(v-z) <= span*span && supported[v*W+u] >= y-1) return -1;
        }
    }
    return top;
}

Vector3 Voxels::unstable(Vector3 center, float radius, const PackedVector3Array &supports) const {
    Vector3 result(sky,sky,sky);
    if (!center.is_finite() || !(radius > 0 && radius <= HALF_SIZE * 2)) return result;
    // Include the first solid sample just outside the carving sphere.
    float reach = radius + .5f;
    float best = reach*reach;
    auto low = [&](float t) { return int(std::clamp((t-reach)*2, 1.f, float(W-1))); };
    auto high = [&](float t) { return int(std::clamp((t+reach)*2, 0.f, float(W-2))); };
    for (int z = low(center.z+HALF_SIZE); z <= high(center.z+HALF_SIZE); ++z) {
        for (int x = low(center.x+HALF_SIZE); x <= high(center.x+HALF_SIZE); ++x) {
            int bottom = std::max(low(center.y+10),supported[z*W+x]+2);
            for (int y = bottom; y <= std::min(H-2,high(center.y+10)); ++y) {
                if (field[index(x,y,z)] < 0 || field[index(x,y-1,z)] >= 0) continue;
                Vector3 p(x*.5f-HALF_SIZE, y*.5f-10, z*.5f-HALF_SIZE);
                float dist = center.distance_squared_to(p);
                if (dist <= best && loose_top(x,y,z,supports,false) >= 0) {
                    best = dist;
                    result = p;
                }
            }
        }
    }
    return result;
}

bool Voxels::collapse(Vector3 at, const PackedVector3Array &supports) {
    pieces = Array();
    if (!at.is_finite() || std::abs(at.x) >= HALF_SIZE || std::abs(at.z) >= HALF_SIZE ||
            at.y < -10 || at.y >= 37.75f) return false;
    int cx = int(std::round(at.x*2))+ORIGIN, y = int(std::round(at.y*2))+20, cz = int(std::round(at.z*2))+ORIGIN;
    if (loose_top(cx,y,cz,supports,false) < 0) return false;
    // Break only the local layer, leaving the floor and stacked tunnels intact.
    std::vector<int> cut;
    for (int z = std::max(1,cz-4); z <= std::min(W-2,cz+4); ++z) {
        for (int x = std::max(1,cx-4); x <= std::min(W-2,cx+4); ++x) {
            if ((x-cx)*(x-cx)+(z-cz)*(z-cz) > 16 || density(x,y,z) < 0) continue;
            int bottom = y - int(density(x,y-1,z) >= 0);
            int top = loose_top(x,bottom,z,supports,true);
            for (int i = bottom; i <= top; ++i) cut.push_back(index(x,i,z));
        }
    }
    edit_extent = 0;
    detach(cut,at);
    crumble(cut,at);
    return true;
}

// Pack a detached component into 1.5 m bins. Shrink sparse bounds to the
// integrated solid volume so dropped debris cannot generate extra soil.
void Voxels::detach(const std::vector<int> &cells, Vector3 center) {
    struct Piece { AABB bounds; float volume = 0; };
    std::map<int,Piece> bins;
    for (int i : cells) {
        int x = i / H % W, y = i % H, z = i / (H*W);
        Vector3 p(x*.5f-HALF_SIZE, y*.5f-10, z*.5f-HALF_SIZE);
        Piece &bin = bins[index(x/3,y/3,z/3)];
        if (bin.volume == 0) bin.bounds.position = p;
        bin.bounds.expand_to(p);
        bin.volume += std::min(500,250 + field[i]) / 4000.f;
        field[i] = -500;
        if (y == WATER_Y) water.clear();
        mark(x,z);
        edit_extent = std::max(edit_extent, center.distance_to(p) + .5f);
    }
    for (auto &[key,bin] : bins) {
        AABB box = bin.bounds.grow(.25f);
        Vector3 size = box.size * std::cbrt(bin.volume/box.get_volume());
        pieces.push_back(AABB(box.get_center()-size*.5f,size));
    }
}

// Every newly detached component touches the cut. Only search its unanchored
// upper samples. A column with a solid path to bedrock proves support.
void Voxels::crumble(const std::vector<int> &cut, Vector3 center) {
    std::vector<int> touched, queue;
    const int offsets[] = {-1, 1, -H, H, -W*H, W*H};
    auto anchored = [&](int i) { return i % H <= supported[i / H]; };
    for (int hole : cut) {
        for (int offset : offsets) {
            int start = hole + offset;
            if (field[start] < 0 || anchored(start) || visited[start]) continue;
            bool stable = false;
            queue.clear();
            queue.push_back(start);
            visited[start] = 1;
            for (size_t j = 0; j < queue.size() && !stable; ++j) {
                for (int step : offsets) {
                    int next = queue[j] + step;
                    if (field[next] < 0) continue;
                    if (anchored(next) || visited[next] == 2) {
                        stable = true;
                        break;
                    }
                    if (visited[next]) continue;
                    visited[next] = 1;
                    queue.push_back(next);
                }
            }
            for (int i : queue) {
                touched.push_back(i);
                visited[i] = 2;
            }
            if (!stable) detach(queue,center);
        }
    }
    for (int i : touched) visited[i] = 0;
}

float Voxels::edit(Vector3 center, float radius, bool add, bool preview) {
    if (!preview && !pieces.is_empty()) pieces = Array();
    if (!center.is_finite() || !(radius > 0 && radius <= HALF_SIZE * 2) ||
            std::abs(center.x) > HALF_SIZE || std::abs(center.z) > HALF_SIZE ||
            center.y < -10 || center.y > 38) return 0;
    // Millimetres throughout. Density is integrated over a 500 mm transition
    // band so overlap and repeat strokes never pay for the same earth twice.
    const int cx = int(std::round(center.x * 1000)) + HALF_SIZE * 1000;
    const int cy = int(std::round(center.y * 1000)) + 10000;
    const int cz = int(std::round(center.z * 1000)) + HALF_SIZE * 1000;
    const int r = int(std::round(radius * 1000)), reach = r + 500;
    int64_t volume = 0;
    std::vector<int> cut;
    bool anchored = false;
    struct Change { int i; int16_t value; };
    std::vector<Change> updates;
    for (int z = std::max(1, (cz-reach)/500); z <= std::min(W-2, (cz+reach)/500); ++z) {
        for (int x = std::max(1, (cx-reach)/500); x <= std::min(W-2, (cx+reach)/500); ++x) {
            for (int y = std::max(1, (cy-reach)/500); y <= std::min(H-2, (cy+reach)/500); ++y) {
                int64_t dx = x * 500 - cx, dy = y * 500 - cy, dz = z * 500 - cz;
                int distance = int(std::sqrt(double(dx*dx + dy*dy + dz*dz)));
                int brush = r - distance;
                if (brush < -500) continue;
                int i = index(x, y, z), old = field[i];
                if (add && old >= 0 && brush >= 0) anchored = true;
                int value = add ? std::max(old, brush) : std::min(old, -brush);
                if (old == value) continue;
                volume += std::abs(std::clamp(old,-250,250) - std::clamp(value,-250,250));
                if (preview) continue;
                updates.push_back({i, int16_t(std::clamp(value, -32767, 32767))});
                if (old >= 0 && value < 0) cut.push_back(i);
            }
        }
    }
    if (volume == 0 || (add && !anchored)) return 0;
    if (!preview) {
        edit_extent = radius + 0.5f;
        int previous = -1;
        for (Change c : updates) {
            int column = c.i / H;
            if (column != previous) {
                if (previous != -1) update_support(previous);
                mark(column % W, column / W);
                previous = column;
            }
            field[c.i] = c.value;
            if (c.i % H == WATER_Y) water.clear();
        }
        if (previous != -1) update_support(previous);
        if (!cut.empty()) crumble(cut, center);
    }
    return float(volume) / 4000.f;
}

// Surface Nets. Each mixed cell supplies one dual vertex. The chunk owning
// an edge emits its quad, using the exact same border vertices as its neighbor.
void Voxels::polygonize(int id, Surface &mesh) const {
    int x0 = (id % ROW) * PATCH, z0 = (id / ROW) * PATCH;
    int x1 = x0 + PATCH + int(x0 + PATCH == W-1), z1 = z0 + PATCH + int(z0 + PATCH == W-1);
    int sx = H, sz = H * (x1 - x0 + 1);
    std::vector<int> ids((z1 - z0 + 1) * sz);
    for (int z = z0-1; z < z1; ++z) {
        for (int x = x0-1; x < x1; ++x) {
            auto column = [](int x, int z) {
                return std::clamp(z,0,W-1) * W + std::clamp(x,0,W-1);
            };
            const int a = column(x,z), b = column(x+1,z), c = column(x,z+1), d = column(x+1,z+1);
            const int16_t *f0 = &field[a*H], *f1 = &field[b*H], *f2 = &field[c*H], *f3 = &field[d*H];
            const int base = (z-z0+1)*sz + (x-x0+1)*sx;
            for (int y = 0; y < H-1; ++y) {
                int values[8] = {f0[y], f1[y], f0[y+1], f1[y+1], f2[y], f3[y], f2[y+1], f3[y+1]};
                int signs = values[0] ^ values[1];
                for (int k = 2; k < 8; ++k) signs |= values[0] ^ values[k];
                if (signs >= 0) continue;
                Vector3 p, normal;
                int count = 0;
                for (int axis = 0; axis < 3; ++axis) {
                    const int bit = 1 << axis;
                    for (int k = 0; k < 8; ++k) {
                        if (k & bit) continue;
                        const int u = values[k], v = values[k|bit];
                        normal[axis] += u-v;
                        if ((u < 0) == (v < 0)) continue;
                        p += Vector3(k&1, (k>>1)&1, (k>>2)&1);
                        p[axis] += float(u) / (u-v);
                        ++count;
                    }
                }
                p /= float(count);
                float natural = ((1-p.z) * ((1-p.x)*ground[a] + p.x*ground[b])
                                + p.z * ((1-p.x)*ground[c] + p.x*ground[d])) * 0.001f;
                Vector3 point = (Vector3(x,y,z) + p) * 0.5f - Vector3(HALF_SIZE,10,HALF_SIZE);
                float depth = natural - point.y;
                int i = base+y;
                ids[i] = int(mesh.vertices.size());
                mesh.vertices.push_back(point);
                mesh.normals.push_back(normal.normalized());
                mesh.colors.emplace_back(std::clamp(std::abs(depth)*8.f,0.f,1.f),
                                         std::clamp(depth*0.25f,0.f,1.f), 0.f);
                if (x < x0 || z < z0 || y == 0) continue;
                auto face = [&](int stride_u, int stride_v) {
                    if (values[0] < 0) std::swap(stride_u, stride_v);
                    int ll = ids[i-stride_u-stride_v], lr = ids[i-stride_v];
                    int ur = ids[i], ul = ids[i-stride_u];
                    mesh.indices.insert(mesh.indices.end(), {ll,lr,ur, ll,ur,ul});
                };
                if ((values[0] ^ values[1]) < 0) face(sz,1);
                if ((values[0] ^ values[2]) < 0) face(sx,sz);
                if ((values[0] ^ values[4]) < 0) face(1,sx);
            }
        }
    }
}

template<class ArrayType, class T>
static ArrayType pack(const std::vector<T> &values) {
    ArrayType packed;
    packed.resize(values.size());
    if (!values.empty()) std::memcpy(packed.ptrw(), values.data(), values.size() * sizeof(T));
    return packed;
}

Dictionary Voxels::remesh() {
    std::vector<int> work;
    for (int i = 0; i < ROW * ROW; ++i) if (dirty_mesh.test(i)) work.push_back(i);
    std::vector<Surface> surfaces(work.size());
    // Worker threads only touch plain geometry. Joining the bounded batch
    // before publication keeps collision, render mesh and density in lockstep.
    std::atomic<size_t> next{0};
    auto build = [&]() {
        for (size_t j = next++; j < work.size(); j = next++) polygonize(work[j], surfaces[j]);
    };
    std::vector<std::thread> threads;
    for (size_t i = 1; i < std::min<size_t>(8, work.size()); ++i) threads.emplace_back(build);
    build();
    for (auto &t : threads) t.join();
    Dictionary result;
    for (size_t j = 0; j < work.size(); ++j) {
        const auto &s = surfaces[j];
        Array arrays;
        arrays.resize(Mesh::ARRAY_MAX);
        arrays[Mesh::ARRAY_VERTEX] = pack<PackedVector3Array>(s.vertices);
        arrays[Mesh::ARRAY_NORMAL] = pack<PackedVector3Array>(s.normals);
        arrays[Mesh::ARRAY_COLOR] = pack<PackedColorArray>(s.colors);
        arrays[Mesh::ARRAY_INDEX] = pack<PackedInt32Array>(s.indices);
        // Avoid Godot unpacking and rebuilding an intermediate TriangleMesh
        // from the GPU mesh when creating a collision shape.
        PackedVector3Array faces;
        faces.resize(s.indices.size());
        Vector3 *out = faces.ptrw();
        for (int32_t i : s.indices) *out++ = s.vertices[i];
        result[work[j]] = Array::make(arrays, faces);
    }
    dirty_mesh.reset();
    return result;
}

PackedByteArray Voxels::read_section(int id) const {
    PackedByteArray result;
    if (id < 0 || id >= COUNT) return result;
    int x0 = id % SIDE * TILE, z0 = id / SIDE * TILE;
    int width = TILE + int(x0 + TILE == W-1), depth = TILE + int(z0 + TILE == W-1);
    int stride = width * H * sizeof(int16_t);
    result.resize(stride * depth);
    uint8_t *out = result.ptrw();
    for (int z = 0; z < depth; ++z) {
        std::memcpy(out + z * stride, &field[index(x0, 0, z0+z)], stride);
    }
    return result;
}

bool Voxels::write_section(int id, PackedByteArray data) {
    if (id < 0 || id >= COUNT) return false;
    int x0 = id % SIDE * TILE, z0 = id / SIDE * TILE;
    int width = TILE + int(x0 + TILE == W-1), depth = TILE + int(z0 + TILE == W-1);
    int stride = width * H * sizeof(int16_t);
    if (data.size() != stride * depth) return false;
    const uint8_t *src = data.ptr();
    for (int z = 0; z < depth; ++z) {
        for (int x = 0; x < width; ++x) {
            const uint8_t *bytes = src + z * stride + x * H * sizeof(int16_t);
            if ((bytes[1] & 128) || !(bytes[2*H-1] & 128)) return false;
            if (x0+x == 0 || x0+x == W-1 || z0+z == 0 || z0+z == W-1) {
                if (std::memcmp(bytes, &field[index(x0+x,0,z0+z)], H * sizeof(int16_t))) return false;
            }
        }
    }
    water.clear();
    for (int z = 0; z < depth; ++z) {
        std::memcpy(&field[index(x0, 0, z0+z)], src + z * stride, stride);
        for (int x = 0; x < width; ++x) update_support((z0+z) * W + x0+x);
    }
    for (int z : {z0, z0+depth-1}) for (int x : {x0, x0+width-1}) mark(x,z);
    return true;
}

PackedInt64Array Voxels::section_hashes() {
    PackedInt64Array result;
    result.resize(COUNT);
    for (int i = 0; i < COUNT; ++i) {
        if (dirty_hash.test(i)) {
            int x0 = i % SIDE * TILE, z0 = i / SIDE * TILE;
            int width = TILE + int(x0 + TILE == W-1), depth = TILE + int(z0 + TILE == W-1);
            uint64_t hash = 14695981039346656037ull;
            for (int z = z0; z < z0 + depth; ++z) {
                const int16_t *src = &field[index(x0, 0, z)];
                for (int j = 0; j < width * H; ++j) hash = (hash ^ uint16_t(src[j])) * 1099511628211ull;
            }
            hashes[i] = int64_t(hash);
        }
        result[i] = hashes[i];
    }
    dirty_hash.reset();
    return result;
}
