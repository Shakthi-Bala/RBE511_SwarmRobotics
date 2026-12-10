/*
 * halfplane.c
 *
 * 2D incremental linear program over half-planes, following van den Berg
 * et al., "Reciprocal n-body Collision Avoidance", ISRR 2011 (the algorithm
 * of the RVO2 library). You do not need to modify this file.
 */
#include "halfplane.h"
#include <math.h>
#include <stdlib.h>

#define HP_EPSILON 1e-9

/****************************************/
/****************************************/

vec2_t vec2(double x, double y)            { vec2_t r = { x, y }; return r; }
vec2_t vec2_add(vec2_t a, vec2_t b)        { return vec2(a.x + b.x, a.y + b.y); }
vec2_t vec2_sub(vec2_t a, vec2_t b)        { return vec2(a.x - b.x, a.y - b.y); }
vec2_t vec2_scale(vec2_t a, double s)      { return vec2(a.x * s, a.y * s); }
double vec2_dot(vec2_t a, vec2_t b)        { return a.x * b.x + a.y * b.y; }
double vec2_det(vec2_t a, vec2_t b)        { return a.x * b.y - a.y * b.x; }
double vec2_length(vec2_t a)               { return sqrt(vec2_dot(a, a)); }

vec2_t vec2_normalize(vec2_t a) {
   double l = vec2_length(a);
   if(l < HP_EPSILON) return vec2(0.0, 0.0);
   return vec2_scale(a, 1.0 / l);
}

/****************************************/
/****************************************/

/*
 * Returns how much 'v' violates the half-plane 'p': positive means that 'v'
 * is on the right of the line (not admissible).
 */
static double violation(const halfplane_t* p, vec2_t v) {
   return vec2_det(p->dir, vec2_sub(p->point, v));
}

/*
 * Solves the problem restricted to the line of half-plane 'k', taking into
 * account the half-planes 0..k-1. Returns 0 if infeasible.
 *
 * If 'opt_dir' is nonzero, 'opt' is a direction and the result is the point
 * furthest along it; otherwise the result is the point closest to 'opt'.
 */
static int lp1(const halfplane_t* planes, int k, double radius,
               vec2_t opt, int opt_dir, vec2_t* result) {
   double dot = vec2_dot(planes[k].point, planes[k].dir);
   double disc = dot * dot + radius * radius - vec2_dot(planes[k].point, planes[k].point);
   if(disc < 0.0) {
      /* The max-speed disk does not touch line k */
      return 0;
   }
   double sqrt_disc = sqrt(disc);
   double t_left  = -dot - sqrt_disc;
   double t_right = -dot + sqrt_disc;
   for(int i = 0; i < k; ++i) {
      double denom = vec2_det(planes[k].dir, planes[i].dir);
      double numer = vec2_det(planes[i].dir, vec2_sub(planes[k].point, planes[i].point));
      if(fabs(denom) <= HP_EPSILON) {
         /* Lines k and i are (almost) parallel */
         if(numer < 0.0) return 0;
         continue;
      }
      double t = numer / denom;
      if(denom >= 0.0) {
         /* Line i bounds line k on the right */
         if(t < t_right) t_right = t;
      }
      else {
         /* Line i bounds line k on the left */
         if(t > t_left) t_left = t;
      }
      if(t_left > t_right) return 0;
   }
   if(opt_dir) {
      if(vec2_dot(opt, planes[k].dir) > 0.0)
         *result = vec2_add(planes[k].point, vec2_scale(planes[k].dir, t_right));
      else
         *result = vec2_add(planes[k].point, vec2_scale(planes[k].dir, t_left));
   }
   else {
      double t = vec2_dot(planes[k].dir, vec2_sub(opt, planes[k].point));
      if(t < t_left)       t = t_left;
      else if(t > t_right) t = t_right;
      *result = vec2_add(planes[k].point, vec2_scale(planes[k].dir, t));
   }
   return 1;
}

/*
 * Incremental 2D linear program. Returns n on success, or the index of the
 * first half-plane that could not be satisfied.
 */
static int lp2(const halfplane_t* planes, int n, double radius,
               vec2_t opt, int opt_dir, vec2_t* result) {
   if(opt_dir) {
      /* 'opt' is a unit direction */
      *result = vec2_scale(opt, radius);
   }
   else if(vec2_dot(opt, opt) > radius * radius) {
      /* Preferred vector outside the disk: start from its projection */
      *result = vec2_scale(vec2_normalize(opt), radius);
   }
   else {
      *result = opt;
   }
   for(int i = 0; i < n; ++i) {
      if(violation(&planes[i], *result) > 0.0) {
         /* The current result violates half-plane i: move onto its line */
         vec2_t old = *result;
         if(!lp1(planes, i, radius, opt, opt_dir, result)) {
            *result = old;
            return i;
         }
      }
   }
   return n;
}

/*
 * Fallback for infeasible problems: starting from half-plane 'begin',
 * minimizes the largest violation.
 */
static void lp3(const halfplane_t* planes, int n, int begin,
                double radius, vec2_t* result) {
   double distance = 0.0;
   halfplane_t* proj = (halfplane_t*)malloc(sizeof(halfplane_t) * (n > 0 ? n : 1));
   for(int i = begin; i < n; ++i) {
      if(violation(&planes[i], *result) > distance) {
         int m = 0;
         for(int j = 0; j < i; ++j) {
            halfplane_t line;
            double det = vec2_det(planes[i].dir, planes[j].dir);
            if(fabs(det) <= HP_EPSILON) {
               /* Parallel lines */
               if(vec2_dot(planes[i].dir, planes[j].dir) > 0.0) continue;
               line.point = vec2_scale(vec2_add(planes[i].point, planes[j].point), 0.5);
            }
            else {
               double s = vec2_det(planes[j].dir, vec2_sub(planes[i].point, planes[j].point)) / det;
               line.point = vec2_add(planes[i].point, vec2_scale(planes[i].dir, s));
            }
            line.dir = vec2_normalize(vec2_sub(planes[j].dir, planes[i].dir));
            proj[m++] = line;
         }
         vec2_t old = *result;
         if(lp2(proj, m, radius, vec2(-planes[i].dir.y, planes[i].dir.x), 1, result) < m) {
            /* Numerical trouble: keep the previous result */
            *result = old;
         }
         distance = violation(&planes[i], *result);
      }
   }
   free(proj);
}

/****************************************/
/****************************************/

vec2_t halfplane_project(const halfplane_t* planes,
                         int n,
                         double v_max,
                         vec2_t v_pref,
                         int* feasible) {
   vec2_t result;
   int fail = lp2(planes, n, v_max, v_pref, 0, &result);
   if(fail < n) {
      lp3(planes, n, fail, v_max, &result);
      if(feasible) *feasible = 0;
   }
   else {
      if(feasible) *feasible = 1;
   }
   return result;
}
