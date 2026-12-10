/*
 * cbf.h
 *
 * Decentralized safety barrier certificate (control barrier function) for
 * single-integrator robots.
 *
 * Reference:
 * - L. Wang et al., "Safety Barrier Certificates for Collisions-Free
 *   Multirobot Systems", IEEE Transactions on Robotics, 33(3):661-674, 2017.
 */
#ifndef CBF_H
#define CBF_H

#include "neighbor.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Computes the CBF-filtered velocity for one robot.
 *
 * The robot is modeled as a single integrator, dp/dt = u: it commands the
 * velocity u of its effective center directly. For each neighbor j the
 * barrier function is
 *
 *   h_ij = |p_i - p_j|^2 - D_s^2
 *
 * and the robot enforces its half of the condition dh_ij/dt >= -gamma h_ij:
 *
 *   -2 (p_i - p_j)^T u_i <= (gamma / 2) h_ij
 *
 * Among the velocities that satisfy all these constraints (and |u| <= v_max),
 * the robot picks the one closest to v_pref (minimally invasive).
 *
 * @param pos      Position of this robot's effective center.
 * @param v_pref   Preferred (nominal) velocity.
 * @param nbrs     The neighbors (only their positions are used).
 * @param n        The number of neighbors.
 * @param ds       Safety distance D_s between effective centers.
 * @param gamma    Barrier gain: how fast h_ij may decrease toward 0.
 * @param v_max    Maximum speed of the effective center.
 * @param feasible If not NULL, set to 0 when no velocity satisfies all the
 *                 constraints, 1 otherwise.
 * @return The new velocity of the effective center.
 */
vec2_t cbf_velocity(vec2_t pos,
                    vec2_t v_pref,
                    const neighbor_t* nbrs,
                    int n,
                    double ds,
                    double gamma,
                    double v_max,
                    int* feasible);

#ifdef __cplusplus
}
#endif

#endif /* CBF_H */
