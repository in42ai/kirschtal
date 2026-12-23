#include "voxels.h"
#include <godot_cpp/classes/mesh.hpp>
#include <godot_cpp/core/math.hpp>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstring>
#include <limits>
#include <map>
#include <thread>

using namespace godot;

void Voxels::_bind_methods() {
    ClassDB::bind_method(D_METHOD("setup", "seed", "map"), &Voxels::setup);
    ClassDB::bind_method(D_METHOD("water_distance", "x", "z"), &Voxels::water_distance);
    ClassDB::bind_static_method("Voxels", D_METHOD("paint", "layers", "scale", "reach"), &Voxels::paint);
    ClassDB::bind_method(D_METHOD("water_mask"), &Voxels::water_mask);
    ClassDB::bind_method(D_METHOD("in_water", "x", "z"), &Voxels::in_water);
    ClassDB::bind_method(D_METHOD("ballistic_hits", "origin", "velocities", "gravity"), &Voxels::ballistic_hits);
    ClassDB::bind_method(D_METHOD("height_at", "x", "z"), &Voxels::height_at);
    ClassDB::bind_method(D_METHOD("bedrock_at", "x", "z"), &Voxels::bedrock_at);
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

// Seeded folds of the meadow, roughly -1.4 to 1.4.
double folds(double x, double z, uint32_t seed) {
    double result = 0;
    for (int scale : {16, 8, 4}) {
        double sx = x / scale, sz = z / scale;
        int u = int(std::floor(sx)), v = int(std::floor(sz));
        auto sample = [=](int a, int b) {
            uint32_t h = seed ^ (a * 0x9e3779b9u) ^ (b * 0x85ebca6bu) ^ (scale * 0xc2b2ae35u);
            h ^= h >> 16;
            h *= 0x7feb352du;
            h ^= h >> 15;
            return (int(h & 65535) - 32768) / 32768.0;
        };
        double s = ramp(u, u + 1, sx), t = ramp(v, v + 1, sz);
        result += scale * ((1-t) * ((1-s) * sample(u,v) + s * sample(u+1,v))
                              + t * ((1-s) * sample(u,v+1) + s * sample(u+1,v+1))) / 20;
    }
    return result;
}

double segment_distance(double x, double z, double ax, double az, double bx, double bz, double &t) {
    const double dx = bx - ax, dz = bz - az, length2 = dx*dx + dz*dz;
    t = length2 > 0 ? std::clamp(((x-ax)*dx + (z-az)*dz) / length2, 0., 1.) : 0.;
    return std::hypot(x - ax - t*dx, z - az - t*dz);
}

// Distance to the nearest point of a curve and that point's own columns, for every
// column of soil within reach. Rows start with x and z.
struct Corridor {
    static constexpr double FAR = 1e9;
    std::vector<double> distance, row;
    int stride;

    Corridor(const PackedFloat64Array &rows, int columns, double reach) :
            distance(Voxels::W * Voxels::W, FAR), row(Voxels::W * Voxels::W * (columns-2)), stride(columns-2) {
        const double *points = rows.ptr();
        for (int i = 1; i < rows.size() / columns; ++i) {
            const double *a = points + (i-1)*columns, *b = points + i*columns;
            auto cell = [](double v) { return std::clamp(int(std::lround(v*2)) + Voxels::ORIGIN, 0, Voxels::W-1); };
            const int x1 = cell(std::max(a[0],b[0]) + reach), z1 = cell(std::max(a[1],b[1]) + reach);
            for (int z = cell(std::min(a[1],b[1]) - reach); z <= z1; ++z) {
                for (int x = cell(std::min(a[0],b[0]) - reach); x <= x1; ++x) {
                    double t;
                    const double d = segment_distance(x*.5 - Voxels::HALF_SIZE, z*.5 - Voxels::HALF_SIZE, a[0], a[1], b[0], b[1], t);
                    const int at = z*Voxels::W + x;
                    if (d >= distance[at]) continue;
                    distance[at] = d;
                    for (int k = 0; k < stride; ++k) row[at*stride + k] = a[k+2] + t*(b[k+2] - a[k+2]);
                }
            }
        }
    }
};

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
    return 0.5f * (y + lower / (lower - upper)) - Voxels::DEPTH;
}

} // namespace

// The bank is shared by terrain generation and shoreline decoration.
// Negative distances are inside the lake or the brook that feeds it.
float Voxels::water_distance(float x, float z) const {
    double u = (x - lake.x) / lake.z, v = (z - lake.y) / lake.w;
    double len = std::hypot(u, v);
    double shore = (len - 1) * (lake.w + (lake.z-lake.w) * u*u / (len*len + .06));
    shore += 1.1 * std::sin(.21*x + .13*z) + .7 * std::sin(.37*z - .12*x);
    double creek = 1e9, t;
    for (int i = 1; i < brook.size(); ++i) {
        creek = std::min(creek, segment_distance(x, z, brook[i-1].x, brook[i-1].y, brook[i].x, brook[i].y, t));
    }
    creek -= 4.1;
    double blend = std::max(0., 1.8-std::abs(shore-creek));
    return float(std::min(shore,creek) - blend*blend/7.2);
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
    visit(ORIGIN + 2 * (HALF_SIZE - 1), ORIGIN + 2 * int(spring.y));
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
            origin.y < -DEPTH) return result;

    auto sample = [&](Vector3 p) {
        Column c(p.x,p.z);
        float y = std::clamp((p.y+DEPTH)*2, 0.f, float(H-1));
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

    constexpr float water_level = WATER_Y*.5f - DEPTH;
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
        float end = descent(-DEPTH);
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

// Signed distance to the edge of each layer of roads in metres, one channel per layer.
// A line is an array of points and a half width, a single point makes a round square.
PackedByteArray Voxels::paint(const Array &layers, int scale, float reach) {
    PackedByteArray image;
    ERR_FAIL_COND_V(layers.size() != 4, image);
    const int side = HALF_SIZE * 2 * scale;
    std::vector<float> field(side * side * 4, reach);
    for (int channel = 0; channel < 4; ++channel) {
        const Array lines = layers[channel];
        for (int i = 0; i < lines.size(); ++i) {
            const Array entry = lines[i];
            const PackedVector2Array points = entry[0];
            const double half = entry[1];
            for (int j = 0; j < points.size(); ++j) {
                const Vector2 a = points[std::max(0,j-1)], b = points[j];
                auto pixel = [=](double v) { return std::clamp(int((v + HALF_SIZE) * scale), 0, side-1); };
                const double r = half + reach;
                const int x1 = pixel(std::max(a.x,b.x) + r), z1 = pixel(std::max(a.y,b.y) + r);
                for (int z = pixel(std::min(a.y,b.y) - r); z <= z1; ++z) {
                    for (int x = pixel(std::min(a.x,b.x) - r); x <= x1; ++x) {
                        double t;
                        float d = segment_distance((x+.5)/scale - HALF_SIZE, (z+.5)/scale - HALF_SIZE, a.x, a.y, b.x, b.y, t) - half;
                        float &v = field[(z*side + x)*4 + channel];
                        v = std::min(v, d);
                    }
                }
            }
        }
    }
    image.resize(field.size() * 2);
    uint16_t *half_floats = reinterpret_cast<uint16_t *>(image.ptrw());
    for (size_t i = 0; i < field.size(); ++i) half_floats[i] = Math::make_half_float(field[i]);
    return image;
}

void Voxels::setup(int64_t seed, const Dictionary &map) {
    water.clear();
    pieces = Array();
    lake = map["lake"];
    brook = map["brook"];
    spring = map["spring"];
    const Vector2 ford = map["ford"], lookout = map["lookout"], mill = map["mill"];
    const Vector3 bridge = map["bridge"];
    const double reach = map["reach"];
    const PackedFloat64Array clearings = map["clearings"];
    const Corridor ridge(map["ridge"], 3, 9);
    std::vector<Corridor> lanes;
    const Array beds = map["lanes"];
    for (int i = 0; i < beds.size(); ++i) lanes.emplace_back(beds[i], 5, 26);
    field.resize(W * W * H);
    ground.resize(W * W);
    rock.resize(W * W);
    supported.resize(W * W);
    visited.resize(field.size());
    for (int z = 0; z < W; ++z) {
        for (int x = 0; x < W; ++x) {
            int column = z * W + x;
            double wx = x * .5 - HALF_SIZE, wz = z * .5 - HALF_SIZE;
            const double r = std::hypot(wx, wz), north = -wz;
            const double fold = folds(wx, wz, seed);
            // A bowl of meadows whose rim climbs towards the mountains in the north.
            double height = 3.2*ramp(34,62,r) + 4.5*ramp(62,104,r) + fold*(.3 + 1.5*ramp(40,80,r));
            height += 7.2*ramp(34,60,north) + 6.4*ramp(66,104,north) + 1.9*fold*ramp(40,70,north);
            height += 2.6 * ramp(88, HALF_SIZE, std::max(std::abs(wx), std::abs(wz)));
            height += (12.5-height) * ramp(17, 5, std::hypot(wx-lookout.x, wz-lookout.y));
            const double crest = ramp(9, 3, ridge.distance[column]);
            height += (ridge.row[column]-height) * crest;
            // The lawn around the bowl is perfectly level.
            const double calm = fold * ramp(24, 32, r) * (1-crest);
            for (int i = 0; i < clearings.size(); i += 5) {
                const double *c = clearings.ptr() + i;
                height += (c[3] + .12*calm - height) * ramp(c[2]+c[4], c[2], std::hypot(wx-c[0], wz-c[1])) * (1-crest);
            }
            // The gorge comes last. It cuts through everything but the rock that bears the bridge.
            const double along = std::abs(wx-bridge.x);
            const double pier = ramp(9, 4, std::abs(wz-bridge.z)) * ramp(reach-1, reach, along) * ramp(reach+8, reach+3, along);
            for (int i = int(lanes.size())-1; i >= 0; --i) {
                const double *bed = &lanes[i].row[column*3];
                const double far = lanes[i].distance[column] + .9*calm;
                if (far < bed[1]+bed[2]) height += (bed[0] + .08*calm - height) * ramp(bed[1]+bed[2], bed[1], far) * (1-pier);
            }
            const double d = water_distance(wx,wz);
            if (d < 0) {
                height = -1 + 5*std::tanh(.15*d);
                // Knee-deep where the lane wades through the brook.
                const double wade = lanes.back().distance[column];
                if (std::hypot(wx-ford.x, wz-ford.y) < 14) height += std::max(0., -1.45-height) * ramp(8, 5, wade);
            } else {
                // Gentle beaches.
                const double bank = -1 + .3*d;
                if (height > bank) height += (bank-height) * ramp(16, 2, d);
                const double plot = ramp(6, 3, std::abs(wx-mill.x)) * ramp(5, 2.5, std::abs(wz-mill.y));
                height += plot * (-1 + 1.3*std::min(d/1.15,1.) - height);
            }
            int h = int(std::round(height * 1000));
            ground[column] = h;
            // Swells of its own, about 21 m below the bowl.
            rock[column] = int16_t(std::round(1000 * (DEPTH - 21.4 + .8*folds(wx, wz, seed ^ 0x51ed270b))));
            supported[column] = (h + DEPTH*1000) / 500;
            for (int y = 0; y < H; ++y) {
                field[column * H + y] = std::clamp(h + DEPTH*1000 - y * 500, -32767, 32767);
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
    rock = source.rock;
    supported = source.supported;
    visited.resize(field.size());
    dirty_mesh.set();
    dirty_hash.set();
}

float Voxels::height_at(float x, float z) const {
    return floor_at(x, sky, z);
}

float Voxels::bedrock_at(float x, float z) const {
    Column c(x, z);
    auto row = [&](int iz) { return (1-c.tx) * rock[iz*W + c.ix] + c.tx * rock[iz*W + c.ix+1]; };
    return ((1-c.tz) * row(c.iz) + c.tz * row(c.iz+1)) * .001f - DEPTH;
}

float Voxels::floor_at(float x, float y, float z) const {
    Column c(x, z);
    int top = int(std::clamp((y + DEPTH) * 2, 0.f, float(H - 2)));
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
            int bottom = std::max(low(center.y+DEPTH),supported[z*W+x]+2);
            for (int y = bottom; y <= std::min(H-2,high(center.y+DEPTH)); ++y) {
                if (field[index(x,y,z)] < 0 || field[index(x,y-1,z)] >= 0) continue;
                Vector3 p(x*.5f-HALF_SIZE, y*.5f-DEPTH, z*.5f-HALF_SIZE);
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
            at.y < -DEPTH || at.y >= HEIGHT-.25f) return false;
    int cx = int(std::round(at.x*2))+ORIGIN, y = int(std::round(at.y*2))+DEPTH*2, cz = int(std::round(at.z*2))+ORIGIN;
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
        Vector3 p(x*.5f-HALF_SIZE, y*.5f-DEPTH, z*.5f-HALF_SIZE);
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
            center.y < -DEPTH || center.y > HEIGHT) return 0;
    // Millimetres throughout. Density is integrated over a 500 mm transition
    // band so overlap and repeat strokes never pay for the same earth twice.
    const int cx = int(std::round(center.x * 1000)) + HALF_SIZE * 1000;
    const int cy = int(std::round(center.y * 1000)) + DEPTH*1000;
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
                int value = add ? std::max(old, brush) : std::min(old, std::max(-brush, rock[z*W + x] - y*500));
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
                Vector3 point = (Vector3(x,y,z) + p) * 0.5f - Vector3(HALF_SIZE,DEPTH,HALF_SIZE);
                float depth = natural - point.y;
                float bed = ((1-p.z) * ((1-p.x)*rock[a] + p.x*rock[b])
                            + p.z * ((1-p.x)*rock[c] + p.x*rock[d])) * 0.001f - DEPTH;
                int i = base+y;
                ids[i] = int(mesh.vertices.size());
                mesh.vertices.push_back(point);
                mesh.normals.push_back(normal.normalized());
                mesh.colors.emplace_back(std::clamp(std::abs(depth)*8.f,0.f,1.f),
                                         std::clamp(depth*0.25f,0.f,1.f),
                                         std::clamp(1.6f - (point.y-bed)*6.f,0.f,1.f));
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
