/*
 * neighbor.h
 *
 * What a robot knows about one of its neighbors.
 * All quantities refer to the neighbor's effective center, in the global
 * frame, in meters and meters per second.
 */
#ifndef NEIGHBOR_H
#define NEIGHBOR_H

#include "halfplane.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
   vec2_t pos; /* position of the neighbor's effective center */
   vec2_t vel; /* velocity of the neighbor's effective center */
} neighbor_t;

#ifdef __cplusplus
}
#endif

#endif /* NEIGHBOR_H */
