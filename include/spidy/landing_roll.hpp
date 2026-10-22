#pragma once
// Landing roll (the fork's launcher option LANDING ROLL): a landing out of a swing goes into the game's own
// moving landing - its roll and run, with A to jump on - instead of its stop-dead one.
//
// The game's side (docs/GAME-SWING-RESEARCH.md, "Oct 21 2026: landing, roll and the jump after it"): its
// landing chooser, HeroStateFallLocal's slot 26 at 0xa70950, never looks at the fall's speed. It picks the
// moving landing (HeroStateJumpLand: a roll for drops over 5 m, every ground move live at once) only while
// the move stick is pushed within 90 degrees of the hero's facing, and never after more than 6 s in its Fall
// state, which is then a hard impact (the stomp). Spidy's flight keeps the game in its Fall from the first
// web on, and sends it no stick there: every landing out of a swing chain was the stomp, the body still for
// about a second (October 19-21: 31 landings faster than 10 m/s, median 0.6 m/s in the second after).
//
// So, with the option on: the stick goes out along the swing's travel from just before the touchdown the
// swing predicts until just after it hands the body over, and the movement module shows the game's land
// check a Fall state younger than 6 s, measured from the swing's last apex (native_movement.cpp).
#include "math.hpp"
#include "swing.hpp"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <optional>

namespace spidy::landing_roll {
// Seconds in the game's Fall state that make its landing a hard impact (6.0 at 0x383479c), and how old the
// land check is shown a state older than about that.
constexpr float hardImpactAge = 6, freshAge = .5f;
// HeroFlavorAnimConfig.JumpLandHeightRangeShort: a moving landing from a longer drop rolls.
constexpr float rollDrop = 5;
// The stick goes out this long before the touchdown the swing predicts, at most soonHoldMs on one
// prediction, and stays afterMs past the hand-over.
constexpr float lead = .2f;
constexpr uint64_t soonHoldMs = 400, afterMs = 300;
// Slower than this across the ground the landing is left to the game.
constexpr float minSpeed = 4;
// The player's own left stick pushed this far is his (flips use it): nothing replaces it.
constexpr float playerStick = .25f;
// A land check within this of a step the swing drove ends a swing; any later one is the game's own fall.
constexpr uint64_t drivenMs = 250;

// The start time of the Fall state the land check is shown: its own, or freshAge before now once it is
// near hardImpactAge old. age: now - start, by the state's own clock (0x20dc660).
inline double freshStart(double start, float age) {
    return std::isfinite(age) && age > hardImpactAge - .5f ? start + (static_cast<double>(age) - freshAge)
                                                            : start;
}
// The height the land check measures the drop from: where the Fall state began, or the swing's last apex
// if that is higher (the state began wherever the first web of the chain left the ground).
inline float fallStart(float stateStart, float apex) {
    return std::isfinite(apex) && std::isfinite(stateStart) ? std::max(stateStart, apex) : stateStart;
}

// The height the body last stopped rising at, or stood at.
class Apex {
  public:
    void step(float height, float upSpeed, bool supported) {
        if (!std::isfinite(height))
            return;
        if (supported || !valid_ || upSpeed > 0)
            height_ = height;
        else
            height_ = std::max(height_, height);
        valid_ = true;
    }
    float height() const {
        return valid_ ? height_ : std::numeric_limits<float>::quiet_NaN();
    }
    void reset() {
        *this = {};
    }

  private:
    float height_{};
    bool valid_{};
};

// Whether a body coming down at `velocity` meets ground within `seconds`: the path of its feet that long,
// and half a metre more each side of it, ends on something it can stand on.
inline bool touchdownSoon(const WorldQueries& world, Vec3 feet, Vec3 velocity, float seconds = lead) {
    if (!finite(feet) || !finite(velocity) || !(velocity.y < -.5f))
        return false;
    const float speed = length(velocity);
    const auto hit = world.raycast(feet + Vec3{0, .5f, 0}, velocity / speed, speed * seconds + 1);
    return hit && hit->normal.y > .6f;
}

// The game's move stick, as XInput's axes: right and forward, -1 to 1.
struct Stick {
    float right{}, forward{};
};
// A full stick along `travel` across the ground, as the game reads its stick: against its camera's level
// forward `ahead` (as game_xr's step into a crawl sends one). None below minSpeed.
inline std::optional<Stick> stickAlong(Vec3 travel, Vec3 ahead) {
    const Vec3 flat{travel.x, 0, travel.z};
    const Vec3 level{ahead.x, 0, ahead.z};
    if (!finite(flat) || !finite(level) || length(flat) < minSpeed || length(level) < .3f)
        return std::nullopt;
    const Vec3 way = normalized(flat), front = normalized(level);
    return Stick{dot(way, cross(front, {0, 1, 0})), dot(way, front)};
}
inline bool playerPushes(float x, float y) {
    return !(std::hypot(x, y) <= playerStick);
}

// When the stick goes out, from the swing's feedback each frame: while the swing has the body and predicts
// a touchdown (soonHoldMs at most), and for afterMs after it hands a body moving fast enough to the game on
// the ground. The travel is the swing's velocity while it had the body.
// Command::landingStick: bit 0 the stick went out; else what held it back: no window (2), the option off
// (4), not steering (8), calibrating (16), on a wall (32), the player's own stick (64), another walk (128),
// no way to send it (too slow, no camera: 256). The swing keeps a landing's bits in Data::landing >> 8.
constexpr uint32_t whyBits = 0x1ff;
inline uint32_t why(bool sent, bool window, bool option, bool steering, bool calibrating, bool wall, bool pushes,
                    bool walking, bool stick) {
    if (sent)
        return 1;
    return (window ? 0u : 2u) | (option ? 0u : 4u) | (steering ? 0u : 8u) | (calibrating ? 16u : 0u) |
           (wall ? 32u : 0u) | (pushes ? 64u : 0u) | (walking ? 128u : 0u) | (stick ? 0u : 256u);
}

class Window {
  public:
    // soon: the swing predicts a touchdown (game_swing::Data::landing bit 0); owned: the swing has the body;
    // grounded: it stands. The travel to send the stick along now, if any.
    std::optional<Vec3> update(uint64_t nowMs, bool soon, bool owned, bool grounded, Vec3 velocity) {
        const Vec3 flat{velocity.x, 0, velocity.z};
        if (owned && finite(flat))
            travel_ = flat;
        if (!owned || !soon)
            soonSince_.reset();
        else if (!soonSince_)
            soonSince_ = nowMs;
        if (wasOwned_ && !owned && grounded && length(travel_) >= minSpeed)
            afterUntil_ = nowMs + afterMs;
        else if (owned || !grounded)
            afterUntil_ = 0;
        wasOwned_ = owned;
        const bool before = soonSince_ && nowMs - *soonSince_ < soonHoldMs;
        const bool after = !owned && nowMs < afterUntil_;
        if ((before || after) && length(travel_) >= minSpeed)
            return travel_;
        return std::nullopt;
    }
    void reset() {
        *this = {};
    }

  private:
    Vec3 travel_{};
    std::optional<uint64_t> soonSince_;
    uint64_t afterUntil_{};
    bool wasOwned_{};
};
} // namespace spidy::landing_roll
