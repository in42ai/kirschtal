#pragma once

#include <godot_cpp/classes/ref.hpp>
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <array>
#include <bitset>
#include <vector>

namespace godot {

class Voxels : public RefCounted {
    GDCLASS(Voxels, RefCounted)

    // 0.5 m samples. Columns run from bedrock (-10 m) to sky (+38 m).
    static constexpr int W = 257, H = 97, TILE = 32, SIDE = 8;
    static constexpr int COUNT = SIDE * SIDE;
    // Keep transfer sectors large enough to compress well, but bound the
    // cost of rebuilding Jolt collision to 8 m squares.
    static constexpr int PATCH = TILE / 2, ROW = (W - 1) / PATCH;
    std::vector<int16_t> field;
    std::vector<int16_t> ground;
    std::vector<uint8_t> supported;
    std::vector<uint8_t> visited;
    static constexpr int WATER_Y = 18; // y = -1 m
    PackedByteArray water;
    void refresh_water();
    std::bitset<ROW * ROW> dirty_mesh;
    uint64_t dirty_hash = 0;
    std::array<int64_t, COUNT> hashes{};
    float edit_extent = 0;
    Array pieces;

    static int index(int x, int y, int z) { return (z * W + x) * H + y; }
    void mark(int x, int z);
    void update_support(int column);
    int loose_top(int x, int y, int z, const PackedVector3Array &supports, bool edge) const;
    void detach(const std::vector<int> &cells, Vector3 center);
    void crumble(const std::vector<int> &cut, Vector3 center);

    struct Surface {
        std::vector<Vector3> vertices, normals;
        std::vector<Color> colors;
        std::vector<int32_t> indices;
    };
    void polygonize(int id, Surface &mesh) const;

protected:
    static void _bind_methods();

public:
    void setup(int64_t seed);
    void copy_field(const Voxels &source);
    int density(int ix, int iy, int iz) const { return field[index(ix, iy, iz)]; }
    float water_distance(float x, float z) const;
    PackedByteArray water_mask();
    bool in_water(float x, float z);
    float height_at(float x, float z) const;
    float floor_at(float x, float y, float z) const;
    PackedFloat32Array layers_at(float x, float z) const;
    float edit(Vector3 center, float radius, bool add, bool preview);
    Array detached_pieces() const { return pieces; }
    Vector3 unstable(Vector3 center, float radius, const PackedVector3Array &supports) const;
    bool collapse(Vector3 at, const PackedVector3Array &supports);
    float changed_radius() const { return edit_extent; }
    Dictionary remesh();
    PackedInt64Array section_hashes();
    PackedByteArray read_section(int id) const;
    bool write_section(int id, PackedByteArray data);
};

} // namespace godot
