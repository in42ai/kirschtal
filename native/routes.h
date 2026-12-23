#pragma once
#include "voxels.h"

namespace godot {
class Routes : public RefCounted {
    GDCLASS(Routes, RefCounted)
    // Each column may contain several separate walkable surfaces.
    struct Point {
        Vector3 pos;
        float ceiling;
        int block = -1;
        int next = -1;
        int work = 0;
        int64_t cost = INT64_MAX;
    };
    // Leave one metre between the route graph and the terrain edge.
    static constexpr int N = Voxels::HALF_SIZE * 2 - 1, ORIGIN = N / 2;
    std::array<int, N * N + 1> first{};
    std::array<uint8_t, N * N> road_cost{};
    std::array<Vector2, N * N> flow{}; // Heading of the road towards the bowl, zero beside it.
    std::vector<float> walkways;
    std::vector<Point> nodes;
    Vector3 bridge_center;
    int bridge_reach = 0, bridge_sections = 0;
    Vector3 brush_position;
    float brush_radius = 0;
    bool brush_add = false;
    Ref<Voxels> preview;
    int column(Vector3 pos) const;
    int near_node(Vector3 pos) const;
    bool open_road(int index, Vector3 pos, Vector3 &ahead) const;

protected:
    static void _bind_methods();

public:
    void set_bridge(Vector3 center, int reach);
    void set_bridge_sections(int mask) { bridge_sections = mask; }
    void set_walkways(PackedVector3Array cells);
    void set_lanes(Array lanes);
    void set_brush(Vector3 center, float radius, bool add);
    void rebuild(Ref<Voxels> land, PackedVector3Array obstacles, bool bridge);
    bool on_road(Vector3 pos) const;
    Vector4 step(Vector3 pos) const;
    PackedVector3Array path(Vector3 pos) const;
};
}
