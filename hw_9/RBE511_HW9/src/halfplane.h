/*
 * halfplane.h
 *
 * The common core of ORCA and of the (decentralized) control barrier
 * function. Both algorithms end with the same question:
 *
 *    "Which vector v is closest to the preferred vector v_pref, among
 *     the vectors that satisfy a set of linear constraints (half-planes)
 *     and that are not longer than v_max?"
 *
 * ORCA builds one half-plane per neighbor in velocity space, from the
 * truncated velocity-obstacle cone. The CBF builds one half-plane per
 * neighbor from the barrier condition. The solver below is the same.
 *
 * The solver is the 2D incremental linear program of van den Berg et al.,
 * "Reciprocal n-body Collision Avoidance", ISRR 2011, the same algorithm
 * used in the RVO2 library (Apache 2.0).
 */
#ifndef HALFPLANE_H
#define HALFPLANE_H

#ifdef __cplusplus
extern "C" {
#endif

/** A 2D vector */
typedef struct {
   double x;
   double y;
} vec2_t;

/**
 * A directed line that defines a half-plane.
 * The admissible half-plane is the one on the LEFT of the line, looking
 * along 'dir' from 'point'.
 */
typedef struct {
   vec2_t point; /* a point on the line */
   vec2_t dir;   /* unit direction of the line */
} halfplane_t;

/* Small vector helpers */
vec2_t vec2(double x, double y);
vec2_t vec2_add(vec2_t a, vec2_t b);
vec2_t vec2_sub(vec2_t a, vec2_t b);
vec2_t vec2_scale(vec2_t a, double s);
double vec2_dot(vec2_t a, vec2_t b);
double vec2_det(vec2_t a, vec2_t b); /* a.x * b.y - a.y * b.x */
double vec2_length(vec2_t a);
vec2_t vec2_normalize(vec2_t a);

/**
 * Finds the vector closest to v_pref that satisfies all the half-planes
 * and has length at most v_max.
 *
 * If the half-planes have no common point inside the disk of radius v_max
 * (the problem is infeasible), the function returns the vector that
 * minimizes the largest violation of any half-plane. This is the same
 * fallback ORCA uses in dense crowds.
 *
 * @param planes   The half-planes.
 * @param n        The number of half-planes.
 * @param v_max    The maximum length of the result.
 * @param v_pref   The preferred vector.
 * @param feasible If not NULL, set to 1 if the problem was feasible, 0 otherwise.
 * @return The vector closest to v_pref.
 */
vec2_t halfplane_project(const halfplane_t* planes,
                         int n,
                         double v_max,
                         vec2_t v_pref,
                         int* feasible);

#ifdef __cplusplus
}
#endif

#endif /* HALFPLANE_H */
