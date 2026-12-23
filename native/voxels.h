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

public:
    // Inclusive half-metre lattice, centred on the bowl.
    static constexpr int HALF_SIZE = 112, ORIGIN = HALF_SIZE * 2, W = ORIGIN * 2 + 1;
    // Columns run from DEPTH metres below the bowl to HEIGHT metres above it.
    static constexpr int DEPTH = 24, HEIGHT = 38, H = (DEPTH + HEIGHT) * 2 + 1;

private:
    static constexpr int TILE = 32, SIDE = (W - 1) / TILE;
    static_assert((W - 1) % TILE == 0);
    static constexpr int COUNT = SIDE * SIDE;
    // Keep transfer sectors large enough to compress well, but bound the
    // cost of rebuilding Jolt collision to 8 m squares.
    static constexpr int PATCH = TILE / 2, ROW = (W - 1) / PATCH;
    std::vector<int16_t> field;
    // Natural elevations in millimetres can exceed 32,767 on the north ridge.
    std::vector<int32_t> ground;
    // Top of the bedrock in millimetres above the bottom sample. Nothing carves it.
    std::vector<int16_t> rock;
    std::vector<uint8_t> supported;
    std::vector<uint8_t> visited;
    static constexpr int WATER_Y = (DEPTH - 1) * 2; // y = -1 m
    PackedByteArray water;
    Vector4 lake; // Centre and radii.
    PackedVector2Array brook;
    Vector2 spring;
    void refresh_water();
    std::bitset<ROW * ROW> dirty_mesh;
    std::bitset<COUNT> dirty_hash;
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
    void setup(int64_t seed, const Dictionary &map);
    static PackedByteArray paint(const Array &layers, int scale, float reach);
    void copy_field(const Voxels &source);
    int density(int ix, int iy, int iz) const { return field[index(ix, iy, iz)]; }
    float water_distance(float x, float z) const;
    PackedByteArray water_mask();
    bool in_water(float x, float z);
    PackedVector4Array ballistic_hits(Vector3 origin, const PackedVector3Array &velocities, float gravity);
    float height_at(float x, float z) const;
    float bedrock_at(float x, float z) const;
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
