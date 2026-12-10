/*
 * orca.c
 *
 * Optimal Reciprocal Collision Avoidance (ORCA), without static obstacles.
 * For each neighbor B, robot A builds one half-plane of admissible
 * velocities (ORCA_A|B), then picks the admissible velocity closest to its
 * preferred velocity.
 */
#include "orca.h"
#include <math.h>
#include <stdlib.h>

/*
 * Each robot takes this share of the responsibility of avoiding a collision.
 * ORCA uses 1/2: both robots move half of the way. The other robot is
 * assumed to do the same.
 */
#define ORCA_RESPONSIBILITY 0.5

/****************************************/
/****************************************/

/*
 * Builds the half-plane ORCA_A|B.
 *
 * The velocity obstacle VO_A|B (truncated at time tau) is the set of relative
 * velocities v_A - v_B that lead to a collision within tau seconds. It is a
 * cone with apex at the origin, tangent to the disk of radius 2R centered at
 * rel_pos, cut by a small disk of radius 2R/tau centered at rel_pos/tau.
 *
 * 'u' is the smallest change to the current relative velocity that takes it
 * out of VO_A|B. Robot A takes half of it: the admissible half-plane starts
 * at v_A + u/2 and faces the direction of u.
 */
static halfplane_t orca_halfplane(vec2_t pos, vec2_t vel,
                                  const neighbor_t* b,
                                  double radius, double tau, double dt) {
   halfplane_t plane;
   vec2_t rel_pos = vec2_sub(b->pos, pos);  /* from A to B */
   vec2_t rel_vel = vec2_sub(vel, b->vel);  /* v_A - v_B */
   double dist_sq = vec2_dot(rel_pos, rel_pos);
   double comb_radius = 2.0 * radius;
   double comb_radius_sq = comb_radius * comb_radius;
   vec2_t u;
   if(dist_sq > comb_radius_sq) {
      /* No overlap yet */
      double inv_tau = 1.0 / tau;
      /* Vector from the center of the cutoff disk to the relative velocity */
      vec2_t w = vec2_sub(rel_vel, vec2_scale(rel_pos, inv_tau));
      double w_len_sq = vec2_dot(w, w);
      double dot1 = vec2_dot(w, rel_pos);
      if(dot1 < 0.0 && dot1 * dot1 > comb_radius_sq * w_len_sq) {
         /* The closest boundary point is on the cutoff disk */
         double w_len = sqrt(w_len_sq);
         vec2_t unit_w = vec2_scale(w, 1.0 / w_len);
         plane.dir = vec2(unit_w.y, -unit_w.x);
         u = vec2_scale(unit_w, comb_radius * inv_tau - w_len);
      }
      else {
         /* The closest boundary point is on one of the two legs of the cone */
         double leg = sqrt(dist_sq - comb_radius_sq);
         if(vec2_det(rel_pos, w) > 0.0) {
            /* Left leg */
            plane.dir = vec2_scale(
               vec2(rel_pos.x * leg - rel_pos.y * comb_radius,
                    rel_pos.x * comb_radius + rel_pos.y * leg),
               1.0 / dist_sq);
         }
         else {
            /* Right leg */
            plane.dir = vec2_scale(
               vec2(rel_pos.x * leg + rel_pos.y * comb_radius,
                    -rel_pos.x * comb_radius + rel_pos.y * leg),
               -1.0 / dist_sq);
         }
         double dot2 = vec2_dot(rel_vel, plane.dir);
         u = vec2_sub(vec2_scale(plane.dir, dot2), rel_vel);
      }
   }
   else {
      /* Already overlapping: get out within one control period */
      double inv_dt = 1.0 / dt;
      vec2_t w = vec2_sub(rel_vel, vec2_scale(rel_pos, inv_dt));
      double w_len = vec2_length(w);
      vec2_t unit_w = vec2_normalize(w);
      plane.dir = vec2(unit_w.y, -unit_w.x);
      u = vec2_scale(unit_w, comb_radius * inv_dt - w_len);
   }
   plane.point = vec2_add(vel, vec2_scale(u, ORCA_RESPONSIBILITY));
   return plane;
}

/****************************************/
/****************************************/

vec2_t orca_velocity(vec2_t pos,
                     vec2_t vel,
                     vec2_t v_pref,
                     const neighbor_t* nbrs,
                     int n,
                     double radius,
                     double tau,
                     double dt,
                     double v_max,
                     int* feasible) {
   halfplane_t* planes = (halfplane_t*)malloc(sizeof(halfplane_t) * (n > 0 ? n : 1));
   int m = 0;
   for(int i = 0; i < n; ++i) {
      /* Skip degenerate data (two robots reported at the same point) */
      if(vec2_length(vec2_sub(pos, nbrs[i].pos)) < 1e-6) continue;
      planes[m++] = orca_halfplane(pos, vel, &nbrs[i], radius, tau, dt);
   }
   vec2_t v_new = halfplane_project(planes, m, v_max, v_pref, feasible);
   free(planes);
   return v_new;
}
