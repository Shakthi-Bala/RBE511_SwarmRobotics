/*
 * cbf.c
 *
 * Decentralized control barrier function for single-integrator robots.
 * For each neighbor j, robot i builds one half-plane of admissible
 * velocities from the barrier condition, then picks the admissible velocity
 * closest to its preferred velocity.
 */
#include "cbf.h"
#include <math.h>
#include <stdlib.h>

/*
 * Each robot takes this share of the barrier condition. With identical
 * robots, alpha_i / (alpha_i + alpha_j) = 1/2.
 */
#define CBF_RESPONSIBILITY 0.5

/****************************************/
/****************************************/

/*
 * Builds the half-plane for neighbor j.
 *
 * With dp = p_i - p_j and h = |dp|^2 - D_s^2, the constraint
 *
 *   -2 dp^T u <= share * gamma * h
 *
 * can be written as n^T u >= c, where n = dp / |dp| points away from the
 * neighbor and c = -share * gamma * h / (2 |dp|). As long as the robots are
 * farther apart than D_s (h > 0), c is negative and u = 0 is admissible:
 * stopping is always safe.
 */
static halfplane_t cbf_halfplane(vec2_t pos, const neighbor_t* nbr,
                                 double ds, double gamma) {
   halfplane_t plane;
   vec2_t dp = vec2_sub(pos, nbr->pos);
   double dist = vec2_length(dp);
   double h = dist * dist - ds * ds;
   vec2_t n = vec2_normalize(dp);
   double c = -CBF_RESPONSIBILITY * gamma * h / (2.0 * dist);
   plane.point = vec2_scale(n, c);
   /* Admissible side (the side n points to) must be on the left of dir */
   plane.dir = vec2(n.y, -n.x);
   return plane;
}

/****************************************/
/****************************************/

vec2_t cbf_velocity(vec2_t pos,
                    vec2_t v_pref,
                    const neighbor_t* nbrs,
                    int n,
                    double ds,
                    double gamma,
                    double v_max,
                    int* feasible) {
   halfplane_t* planes = (halfplane_t*)malloc(sizeof(halfplane_t) * (n > 0 ? n : 1));
   int m = 0;
   for(int i = 0; i < n; ++i) {
      /* Skip degenerate data (two robots reported at the same point) */
      if(vec2_length(vec2_sub(pos, nbrs[i].pos)) < 1e-6) continue;
      planes[m++] = cbf_halfplane(pos, &nbrs[i], ds, gamma);
   }
   vec2_t u = halfplane_project(planes, m, v_max, v_pref, feasible);
   free(planes);
   return u;
}
