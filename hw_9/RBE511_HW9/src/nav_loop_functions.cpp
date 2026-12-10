#include "nav_loop_functions.h"
#include "nav_controller.h"
#include "nav_sensing.h"
#include <buzz/buzzvm.h>
#include <argos3/core/simulator/simulator.h>
#include <argos3/core/simulator/physics_engine/physics_engine.h>
#include <map>

/* Foot-bot body radius (see footbot_entity.cpp in ARGoS) */
static const Real FOOTBOT_BODY_RADIUS = 0.085036758;
/* Two robots closer than this are touching */
static const Real CONTACT_DISTANCE = 2.0 * FOOTBOT_BODY_RADIUS + 0.002;
/* Radius of the goal markers drawn on the floor */
static const Real GOAL_MARKER_RADIUS = 0.04;

/****************************************/
/****************************************/

void CNavLoopFunctions::Init(TConfigurationNode& t_tree) {
   /* Parse the XML attributes */
   int nMsgSize = 100;
   Real fRABRange = 2.0;
   Real fSensingRange = 3.0;
   m_strMethod = "orca";
   m_fTau = 2.0;
   m_fGamma = 1.0;
   m_unRobots = 8;
   m_fCircleRadius = 2.0;
   m_fJitter = 0.02;
   m_fGoalTolerance = 0.1;
   GetNodeAttributeOrDefault(t_tree, "method",         m_strMethod,      m_strMethod);
   GetNodeAttributeOrDefault(t_tree, "tau",            m_fTau,           m_fTau);
   GetNodeAttributeOrDefault(t_tree, "gamma",          m_fGamma,         m_fGamma);
   GetNodeAttributeOrDefault(t_tree, "robots",         m_unRobots,       m_unRobots);
   GetNodeAttributeOrDefault(t_tree, "circle_radius",  m_fCircleRadius,  m_fCircleRadius);
   GetNodeAttributeOrDefault(t_tree, "jitter",         m_fJitter,        m_fJitter);
   GetNodeAttributeOrDefault(t_tree, "goal_tolerance", m_fGoalTolerance, m_fGoalTolerance);
   GetNodeAttributeOrDefault(t_tree, "sensing_range",  fSensingRange,    fSensingRange);
   GetNodeAttributeOrDefault(t_tree, "rab_range",      fRABRange,        fRABRange);
   GetNodeAttributeOrDefault(t_tree, "msg_size",       nMsgSize,         nMsgSize);
   GetNodeAttributeOrDefault(t_tree, "log",            m_strLogFile,     std::string("nav.dat"));
   GetNodeAttributeOrDefault(t_tree, "summary",        m_strSummaryFile, std::string("summary.tsv"));
   GetNodeAttributeOrDefault(t_tree, "trajectories",   m_strTrajFile,    std::string(""));
   if(m_strMethod != "orca" && m_strMethod != "cbf") {
      THROW_ARGOSEXCEPTION("method must be \"orca\" or \"cbf\", got \"" << m_strMethod << "\"");
   }
   /* Place the robots on the circle, facing the center */
   CRandom::CRNG* pcRNG = CRandom::CreateRNG("argos");
   CRange<Real> cJitter(-m_fJitter, m_fJitter);
   for(UInt32 i = 0; i < m_unRobots; ++i) {
      CRadians cAngle = CRadians::TWO_PI * (static_cast<Real>(i) / m_unRobots);
      CVector2 cNominal(m_fCircleRadius, cAngle);
      CVector3 cPos(cNominal.GetX() + pcRNG->Uniform(cJitter),
                    cNominal.GetY() + pcRNG->Uniform(cJitter),
                    0.0);
      CQuaternion cOrient;
      cOrient.FromAngleAxis(cAngle + CRadians::PI, CVector3::Z);
      std::ostringstream ossId;
      ossId << "fb" << i;
      CFootBotEntity* pcFB = new CFootBotEntity(
         ossId.str(),  // robot id
         "fbc",        // controller id as defined in the .argos file
         cPos,
         cOrient,
         fRABRange,    // communication range in meters
         nMsgSize);    // max message size in bytes
      AddEntity(*pcFB);
      m_vecRobots.push_back(pcFB);
      /* The goal is the diametrically opposite point */
      m_vecGoals.push_back(-cNominal);
   }
   /* Let Buzz do its housekeeping (it must see the robots) */
   CBuzzLoopFunctions::Init(t_tree);
   /* Tell the robots what to do */
   PushParams();
   ResetMetrics();
   /* Prepare the sensor */
   CNavSensing::GetInstance().SetRange(fSensingRange);
   CNavSensing::GetInstance().Clear();
}

/****************************************/
/****************************************/

void CNavLoopFunctions::Reset() {
   PushParams();
   ResetMetrics();
   CNavSensing::GetInstance().Clear();
}

/****************************************/
/****************************************/

void CNavLoopFunctions::PreStep() {
   /* Runs after the physics update and before the robots' control step */
   UpdateSensing();
}

/****************************************/
/****************************************/

void CNavLoopFunctions::UpdateSensing() {
   Real fDT = CPhysicsEngine::GetSimulationClockTick();
   for(size_t i = 0; i < m_vecRobots.size(); ++i) {
      CBuzzControllerNav& cCtrl = dynamic_cast<CBuzzControllerNav&>(
         m_vecRobots[i]->GetControllableEntity().GetController());
      const CVector3& cQ = m_vecRobots[i]->GetEmbodiedEntity().GetOriginAnchor().Position;
      CRadians cYaw, cTmp1, cTmp2;
      m_vecRobots[i]->GetEmbodiedEntity().GetOriginAnchor().Orientation.ToEulerAngles(cYaw, cTmp1, cTmp2);
      /* Effective center: p = q + D (cos theta, sin theta) */
      CVector2 cP(cQ.GetX(), cQ.GetY());
      cP += CVector2(cCtrl.GetOffset(), cYaw);
      CNavSensing::GetInstance().Update(m_vecRobots[i]->GetId(), cP, fDT);
   }
}

/****************************************/
/****************************************/

void CNavLoopFunctions::BuzzBytecodeUpdated() {
   /* A new script was uploaded from the editor: the globals are gone */
   PushParams();
}

/****************************************/
/****************************************/

void CNavLoopFunctions::Destroy() {
   if(m_cLog.is_open()) m_cLog.close();
   if(m_cTraj.is_open()) m_cTraj.close();
}

/****************************************/
/****************************************/

void CNavLoopFunctions::PushParams() {
   std::map<std::string, CVector2> mapGoals;
   for(size_t i = 0; i < m_vecRobots.size(); ++i) {
      mapGoals[m_vecRobots[i]->GetId()] = m_vecGoals[i];
   }
   BuzzForeachVM([this, &mapGoals](const std::string& str_id, buzzvm_t t_vm) {
         BuzzPut(t_vm, "METHOD", m_strMethod);
         BuzzPut(t_vm, "TAU",    static_cast<float>(m_fTau));
         BuzzPut(t_vm, "GAMMA",  static_cast<float>(m_fGamma));
         BuzzTableOpen(t_vm, "GOAL");
         BuzzTablePut(t_vm, "x", static_cast<float>(mapGoals[str_id].GetX()));
         BuzzTablePut(t_vm, "y", static_cast<float>(mapGoals[str_id].GetY()));
         BuzzTableClose(t_vm);
      });
}

/****************************************/
/****************************************/

void CNavLoopFunctions::ResetMetrics() {
   m_vecArrival.assign(m_vecRobots.size(), -1.0);
   m_vecInContact.assign(m_vecRobots.size() * m_vecRobots.size(), false);
   m_unCollisions = 0;
   m_fMinDist = 1e6;
   m_bSummaryWritten = false;
   if(m_cLog.is_open()) m_cLog.close();
   if(m_strLogFile != "") {
      m_cLog.open(m_strLogFile.c_str(), std::ofstream::out | std::ofstream::trunc);
      m_cLog << "time\tarrived\tmin_dist\tcollisions" << std::endl;
   }
   if(m_strTrajFile != "") {
      if(m_cTraj.is_open()) m_cTraj.close();
      m_cTraj.open(m_strTrajFile.c_str(), std::ofstream::out | std::ofstream::trunc);
      m_cTraj << "time\trobot\tx\ty" << std::endl;
   }
}

/****************************************/
/****************************************/

Real CNavLoopFunctions::Now() {
   return GetSpace().GetSimulationClock() * CPhysicsEngine::GetSimulationClockTick();
}

/****************************************/
/****************************************/

void CNavLoopFunctions::PostStep() {
   size_t unN = m_vecRobots.size();
   Real fNow = Now();
   /* Robot positions */
   std::vector<CVector2> vecPos(unN);
   for(size_t i = 0; i < unN; ++i) {
      const CVector3& cP = m_vecRobots[i]->GetEmbodiedEntity().GetOriginAnchor().Position;
      vecPos[i].Set(cP.GetX(), cP.GetY());
   }
   /* Safety: distances and contacts */
   Real fMinNow = 1e6;
   for(size_t i = 0; i < unN; ++i) {
      for(size_t j = i + 1; j < unN; ++j) {
         Real fDist = (vecPos[i] - vecPos[j]).Length();
         if(fDist < fMinNow) fMinNow = fDist;
         bool bContact = (fDist < CONTACT_DISTANCE);
         if(bContact && !m_vecInContact[i * unN + j]) ++m_unCollisions;
         m_vecInContact[i * unN + j] = bContact;
      }
   }
   if(fMinNow < m_fMinDist) m_fMinDist = fMinNow;
   /* Liveness: arrivals */
   UInt32 unArrived = 0;
   for(size_t i = 0; i < unN; ++i) {
      if(m_vecArrival[i] < 0.0 &&
         (vecPos[i] - m_vecGoals[i]).Length() < m_fGoalTolerance) {
         m_vecArrival[i] = fNow;
      }
      if(m_vecArrival[i] >= 0.0) ++unArrived;
   }
   /* Log */
   if(m_cLog.is_open()) {
      m_cLog << fNow << "\t" << unArrived << "\t" << fMinNow << "\t" << m_unCollisions << "\n";
   }
   if(m_cTraj.is_open()) {
      for(size_t i = 0; i < unN; ++i) {
         m_cTraj << fNow << "\t" << i << "\t" << vecPos[i].GetX() << "\t" << vecPos[i].GetY() << "\n";
      }
   }
}

/****************************************/
/****************************************/

bool CNavLoopFunctions::IsExperimentFinished() {
   for(size_t i = 0; i < m_vecArrival.size(); ++i) {
      if(m_vecArrival[i] < 0.0) return false;
   }
   return true;
}

/****************************************/
/****************************************/

void CNavLoopFunctions::PostExperiment() {
   if(m_bSummaryWritten) return;
   m_bSummaryWritten = true;
   /*
    * Makespan: time of the last arrival.
    * Flowtime: sum of the arrival times.
    * A robot that never arrived counts as arriving at the end of the run,
    * so check the 'arrived' column before trusting these two numbers.
    */
   Real fEnd = Now();
   UInt32 unArrived = 0;
   Real fMakespan = 0.0;
   Real fFlowtime = 0.0;
   for(size_t i = 0; i < m_vecArrival.size(); ++i) {
      Real fT = (m_vecArrival[i] >= 0.0) ? m_vecArrival[i] : fEnd;
      if(m_vecArrival[i] >= 0.0) ++unArrived;
      if(fT > fMakespan) fMakespan = fT;
      fFlowtime += fT;
   }
   /* Append to the summary file, writing the header if the file is new */
   std::ifstream cCheck(m_strSummaryFile.c_str());
   bool bNew = !cCheck.good() || cCheck.peek() == std::ifstream::traits_type::eof();
   cCheck.close();
   std::ofstream cSummary(m_strSummaryFile.c_str(), std::ofstream::out | std::ofstream::app);
   if(bNew) {
      cSummary << "method\trobots\ttau\tgamma\tseed\tarrived\tmakespan\tflowtime\tmin_dist\tcollisions" << std::endl;
   }
   cSummary << m_strMethod << "\t"
            << m_vecRobots.size() << "\t"
            << m_fTau << "\t"
            << m_fGamma << "\t"
            << CSimulator::GetInstance().GetRandomSeed() << "\t"
            << unArrived << "\t"
            << fMakespan << "\t"
            << fFlowtime << "\t"
            << m_fMinDist << "\t"
            << m_unCollisions << std::endl;
   LOG << "[HW9] " << m_strMethod
       << " robots=" << m_vecRobots.size()
       << " tau=" << m_fTau
       << " gamma=" << m_fGamma
       << " arrived=" << unArrived << "/" << m_vecRobots.size()
       << " makespan=" << fMakespan
       << " flowtime=" << fFlowtime
       << " min_dist=" << m_fMinDist
       << " collisions=" << m_unCollisions << std::endl;
}

/****************************************/
/****************************************/

CColor CNavLoopFunctions::GetFloorColor(const CVector2& c_position_on_plane) {
   for(size_t i = 0; i < m_vecGoals.size(); ++i) {
      if((c_position_on_plane - m_vecGoals[i]).SquareLength() < GOAL_MARKER_RADIUS * GOAL_MARKER_RADIUS) {
         return CColor::GRAY50;
      }
   }
   return CColor::WHITE;
}

/****************************************/
/****************************************/

REGISTER_LOOP_FUNCTIONS(CNavLoopFunctions, "nav_loop_functions");
