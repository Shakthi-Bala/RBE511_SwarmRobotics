#ifndef NAV_SENSING_H
#define NAV_SENSING_H

#include <argos3/core/utility/math/vector2.h>
#include <map>
#include <string>
#include <vector>
#include "neighbor.h"

using namespace argos;

/**
 * An ideal relative position-and-velocity sensor.
 *
 * ORCA assumes that every robot knows the position and the velocity of each
 * neighbor, without communication. We simulate this with a snapshot of the
 * effective centers of all the robots, taken by the loop functions at the
 * beginning of every control step. Velocities are estimated from the motion
 * during the previous step.
 *
 * A robot only "sees" the robots within the sensing range.
 */
class CNavSensing {

public:

   struct SState {
      CVector2 Position; ///< effective center (m)
      CVector2 Velocity; ///< velocity of the effective center (m/s)
   };

   /** The single instance */
   static CNavSensing& GetInstance();

   /** Forgets everything (called on reset) */
   void Clear();

   /**
    * Records the current effective center of a robot and estimates its
    * velocity from the previous recorded position.
    */
   void Update(const std::string& str_id, const CVector2& c_pos, Real f_dt);

   /** Returns false if the robot is unknown */
   bool GetState(const std::string& str_id, SState& s_state) const;

   /** Returns the robots within the sensing range of the given robot */
   void GetNeighbors(const std::string& str_id, std::vector<neighbor_t>& vec_nbrs) const;

   inline void SetRange(Real f_range) { m_fRange = f_range; }
   inline Real GetRange() const { return m_fRange; }

private:

   CNavSensing() : m_fRange(3.0) {}

   std::map<std::string, SState> m_mapStates;
   Real m_fRange;
};

#endif
