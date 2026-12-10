#include "nav_controller.h"
#include "orca.h"
#include "cbf.h"
#include "nav_sensing.h"
#include <argos3/core/simulator/physics_engine/physics_engine.h>
#include <vector>

/* Foot-bot geometry (see footbot_entity.cpp in ARGoS) */
static const Real FOOTBOT_BODY_RADIUS = 0.085036758;
static const Real FOOTBOT_AXLE        = 0.14;

/****************************************/
/****************************************/

/*
 * Helpers to read Buzz values from C++
 */

/* Returns the controller that owns the VM */
static CBuzzControllerNav* GetController(buzzvm_t vm) {
   buzzvm_pushs(vm, buzzvm_string_register(vm, "controller", 1));
   buzzvm_gload(vm);
   CBuzzControllerNav* pc = reinterpret_cast<CBuzzControllerNav*>(buzzvm_stack_at(vm, 1)->u.value);
   buzzvm_pop(vm);
   return pc;
}

/* Reads t[key] as a number; returns false if missing or not a number */
static bool TableGetNumber(buzzvm_t vm, buzzobj_t t, const char* key, double& f_val) {
   buzzvm_push(vm, t);
   buzzvm_pushs(vm, buzzvm_string_register(vm, key, 1));
   buzzvm_tget(vm);
   buzzobj_t o = buzzvm_stack_at(vm, 1);
   bool bOK = true;
   if(buzzobj_isfloat(o))    f_val = buzzobj_getfloat(o);
   else if(buzzobj_isint(o)) f_val = buzzobj_getint(o);
   else                      bOK = false;
   buzzvm_pop(vm);
   return bOK;
}

/* Reads a table {.x, .y} as a vec2_t */
static bool GetVec2(buzzvm_t vm, buzzobj_t t, vec2_t& s_vec) {
   if(!buzzobj_istable(t)) return false;
   return TableGetNumber(vm, t, "x", s_vec.x) &&
          TableGetNumber(vm, t, "y", s_vec.y);
}

/* Reads a number */
static bool GetNumber(buzzobj_t o, double& f_val) {
   if(buzzobj_isfloat(o))    { f_val = buzzobj_getfloat(o); return true; }
   if(buzzobj_isint(o))      { f_val = buzzobj_getint(o);   return true; }
   return false;
}

/*
 * Reads the arguments common to orca() and cbf(): v_pref and a positive
 * number. Also fetches this robot's state and its neighbors from the sensor.
 */
static bool GetArgs(buzzvm_t vm, const char* str_sig, const char* str_param,
                    CBuzzControllerNav*& pc_ctrl,
                    vec2_t& s_pos, vec2_t& s_vel, vec2_t& s_vpref, double& f_param,
                    std::vector<neighbor_t>& vec_nbrs) {
   if(buzzvm_lnum(vm) != 2) {
      buzzvm_seterror(vm, BUZZVM_ERROR_LNUM, "%s: expected 2 arguments", str_sig);
      return false;
   }
   buzzvm_lload(vm, 1); bool bPref  = GetVec2(vm, buzzvm_stack_at(vm, 1), s_vpref); buzzvm_pop(vm);
   buzzvm_lload(vm, 2); bool bParam = GetNumber(buzzvm_stack_at(vm, 1), f_param);   buzzvm_pop(vm);
   if(!bPref) {
      buzzvm_seterror(vm, BUZZVM_ERROR_TYPE, "%s: v_pref must be a table {.x,.y}", str_sig);
      return false;
   }
   if(!bParam || f_param <= 0.0) {
      buzzvm_seterror(vm, BUZZVM_ERROR_TYPE, "%s: %s must be a positive number", str_sig, str_param);
      return false;
   }
   pc_ctrl = GetController(vm);
   CNavSensing::SState sMe;
   if(!CNavSensing::GetInstance().GetState(pc_ctrl->GetId(), sMe)) {
      buzzvm_seterror(vm, BUZZVM_ERROR_TYPE, "%s: no sensor data yet for robot %s", str_sig, pc_ctrl->GetId().c_str());
      return false;
   }
   s_pos = vec2(sMe.Position.GetX(), sMe.Position.GetY());
   s_vel = vec2(sMe.Velocity.GetX(), sMe.Velocity.GetY());
   CNavSensing::GetInstance().GetNeighbors(pc_ctrl->GetId(), vec_nbrs);
   return true;
}

/* Pushes {.x, .y} on the stack and returns it */
static int ReturnVec2(buzzvm_t vm, CBuzzControllerNav* pc_ctrl, const vec2_t& s_vec) {
   buzzobj_t tRet = buzzheap_newobj(vm, BUZZTYPE_TABLE);
   pc_ctrl->TablePut(tRet, "x", static_cast<Real>(s_vec.x));
   pc_ctrl->TablePut(tRet, "y", static_cast<Real>(s_vec.y));
   buzzvm_push(vm, tRet);
   return buzzvm_ret1(vm);
}

/****************************************/
/****************************************/

/*
 * orca(v_pref, tau)
 */
static int BuzzORCA(buzzvm_t vm) {
   CBuzzControllerNav* pcCtrl;
   vec2_t sPos, sVel, sVPref;
   double fTau;
   std::vector<neighbor_t> vecNbrs;
   if(!GetArgs(vm, "orca(v_pref,tau)", "tau", pcCtrl, sPos, sVel, sVPref, fTau, vecNbrs))
      return vm->state;
   vec2_t sNew = orca_velocity(sPos, sVel, sVPref,
                               vecNbrs.data(), static_cast<int>(vecNbrs.size()),
                               pcCtrl->GetEffectiveRadius(),
                               fTau,
                               pcCtrl->GetControlPeriod(),
                               pcCtrl->GetMaxSpeed(),
                               NULL);
   return ReturnVec2(vm, pcCtrl, sNew);
}

/****************************************/
/****************************************/

/*
 * cbf(v_pref, gamma)
 */
static int BuzzCBF(buzzvm_t vm) {
   CBuzzControllerNav* pcCtrl;
   vec2_t sPos, sVel, sVPref;
   double fGamma;
   std::vector<neighbor_t> vecNbrs;
   if(!GetArgs(vm, "cbf(v_pref,gamma)", "gamma", pcCtrl, sPos, sVel, sVPref, fGamma, vecNbrs))
      return vm->state;
   vec2_t sNew = cbf_velocity(sPos, sVPref,
                              vecNbrs.data(), static_cast<int>(vecNbrs.size()),
                              2.0 * pcCtrl->GetEffectiveRadius(), /* D_s */
                              fGamma,
                              pcCtrl->GetMaxSpeed(),
                              NULL);
   return ReturnVec2(vm, pcCtrl, sNew);
}

/****************************************/
/****************************************/

CBuzzControllerNav::CBuzzControllerNav() :
   m_fOffset(0.07),
   m_fEffRadius(0.0),
   m_fMaxSpeed(0.15),
   m_fDT(0.1) {}

/****************************************/
/****************************************/

CBuzzControllerNav::~CBuzzControllerNav() {}

/****************************************/
/****************************************/

void CBuzzControllerNav::Init(TConfigurationNode& t_node) {
   /* These must be set before the parent's Init(), which loads the script */
   Real fMargin = 0.01;
   GetNodeAttributeOrDefault(t_node, "offset",    m_fOffset,   m_fOffset);
   GetNodeAttributeOrDefault(t_node, "margin",    fMargin,     fMargin);
   GetNodeAttributeOrDefault(t_node, "max_speed", m_fMaxSpeed, m_fMaxSpeed);
   m_fEffRadius = FOOTBOT_BODY_RADIUS + m_fOffset + fMargin;
   m_fDT = CPhysicsEngine::GetSimulationClockTick();
   CBuzzControllerFootBot::Init(t_node);
}

/****************************************/
/****************************************/

buzzvm_state CBuzzControllerNav::RegisterFunctions() {
   CBuzzControllerFootBot::RegisterFunctions();
   /* Functions */
   buzzvm_pushs(m_tBuzzVM, buzzvm_string_register(m_tBuzzVM, "orca", 1));
   buzzvm_pushcc(m_tBuzzVM, buzzvm_function_register(m_tBuzzVM, BuzzORCA));
   buzzvm_gstore(m_tBuzzVM);
   buzzvm_pushs(m_tBuzzVM, buzzvm_string_register(m_tBuzzVM, "cbf", 1));
   buzzvm_pushcc(m_tBuzzVM, buzzvm_function_register(m_tBuzzVM, BuzzCBF));
   buzzvm_gstore(m_tBuzzVM);
   /* Constants */
   Register("OFFSET",     m_fOffset);
   Register("AXLE",       FOOTBOT_AXLE);
   Register("EFF_RADIUS", m_fEffRadius);
   Register("MAX_SPEED",  m_fMaxSpeed);
   Register("DT",         m_fDT);
   return m_tBuzzVM->state;
}

/****************************************/
/****************************************/

REGISTER_CONTROLLER(CBuzzControllerNav, "buzz_controller_nav");
