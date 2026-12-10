#ifndef NAV_CONTROLLER_H
#define NAV_CONTROLLER_H

#include <buzz/argos/buzz_controller_footbot.h>

using namespace argos;

/**
 * A foot-bot Buzz controller that adds two functions to Buzz:
 *
 *   orca(v_pref, tau)   -> {.x, .y}
 *   cbf(v_pref, gamma)  -> {.x, .y}
 *
 * Both take the preferred velocity of the effective center and return the
 * velocity to use. They get the position and velocity of this robot and of
 * its neighbors from an ideal sensor (see nav_sensing.h).
 *
 * and these constants:
 *
 *   OFFSET     distance D between the wheel axle center and the effective center (m)
 *   AXLE       distance between the wheels (m)
 *   EFF_RADIUS effective radius R = body radius + D + margin (m)
 *   MAX_SPEED  maximum speed of the effective center (m/s)
 *   DT         control period (s)
 *
 * See hw9.bzz for how to use them.
 */
class CBuzzControllerNav : public CBuzzControllerFootBot {

public:

   CBuzzControllerNav();
   virtual ~CBuzzControllerNav();

   virtual void Init(TConfigurationNode& t_node);

   inline Real GetOffset() const { return m_fOffset; }
   inline Real GetEffectiveRadius() const { return m_fEffRadius; }
   inline Real GetMaxSpeed() const { return m_fMaxSpeed; }
   inline Real GetControlPeriod() const { return m_fDT; }

protected:

   virtual buzzvm_state RegisterFunctions();

private:

   /** Distance D between the wheel axle center and the effective center */
   Real m_fOffset;
   /** Effective radius R */
   Real m_fEffRadius;
   /** Maximum speed of the effective center */
   Real m_fMaxSpeed;
   /** Control period */
   Real m_fDT;
};

#endif
