/*
 * orca.h
 *
 * Optimal Reciprocal Collision Avoidance (ORCA).
 *
 * References:
 * - van den Berg et al., "Reciprocal n-body Collision Avoidance", ISRR 2011.
 * - Snape et al., "Smooth and Collision-Free Navigation for Multiple Robots
 *   Under Differential-Drive Constraints", IROS 2010.
 */
#ifndef ORCA_H
#define ORCA_H

#include "neighbor.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Computes the ORCA velocity for one robot.
 *
 * @param pos      Position of this robot's effective center.
 * @param vel      Current velocity of this robot's effective center.
 * @param v_pref   Preferred velocity (where the robot would like to go).
 * @param nbrs     The neighbors.
 * @param n        The number of neighbors.
 * @param radius   Effective radius R of each robot (R = r + D).
 * @param tau      Time horizon: the robot avoids collisions that would
 *                 happen within tau seconds if all velocities stayed constant.
 * @param dt       Control period (used only if two robots already overlap).
 * @param v_max    Maximum speed of the effective center.
 * @param feasible If not NULL, set to 0 when no velocity satisfies all the
 *                 ORCA half-planes, 1 otherwise.
 * @return The new velocity of the effective center.
 */
vec2_t orca_velocity(vec2_t pos,
                     vec2_t vel,
                     vec2_t v_pref,
                     const neighbor_t* nbrs,
                     int n,
                     double radius,
                     double tau,
                     double dt,
                     double v_max,
                     int* feasible);

#ifdef __cplusplus
}
#endif

#endif /* ORCA_H */
