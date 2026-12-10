#ifndef NAV_LOOP_FUNCTIONS_H
#define NAV_LOOP_FUNCTIONS_H

#include <buzz/argos/buzz_loop_functions.h>
#include <argos3/core/utility/math/rng.h>
#include <argos3/core/utility/math/vector2.h>
#include <argos3/plugins/robots/foot-bot/simulator/footbot_entity.h>
#include <fstream>
#include <vector>

using namespace argos;

/**
 * Circle-swap scenario: N foot-bots start evenly spaced on a circle and must
 * reach the diametrically opposite point.
 *
 * The loop functions:
 * - place the robots and tell each robot its goal (Buzz global GOAL);
 * - feed the ideal position-and-velocity sensor used by orca() and cbf();
 * - tell the robots which method and parameters to use (Buzz globals
 *   METHOD, TAU, GAMMA);
 * - measure safety (minimum distance, collisions) and liveness (arrivals,
 *   makespan, flowtime);
 * - write a per-step log and a one-line summary per run.
 */
class CNavLoopFunctions : public CBuzzLoopFunctions {

public:

   CNavLoopFunctions() {}
   virtual ~CNavLoopFunctions() {}

   virtual void Init(TConfigurationNode& t_tree);
   virtual void Reset();
   virtual void PreStep();
   virtual void PostStep();
   virtual bool IsExperimentFinished();
   virtual void PostExperiment();
   virtual void Destroy();
   virtual CColor GetFloorColor(const CVector2& c_position_on_plane);
   virtual void BuzzBytecodeUpdated();

private:

   /** Puts METHOD, TAU, GAMMA and GOAL into every Buzz VM */
   void PushParams();

   /** Opens the per-step log and clears the metrics */
   void ResetMetrics();

   /** Current simulated time in seconds */
   Real Now();

   /** Feeds the ideal sensor with the current effective centers */
   void UpdateSensing();

private:

   /* Parameters */
   std::string m_strMethod;
   Real m_fTau;
   Real m_fGamma;
   UInt32 m_unRobots;
   Real m_fCircleRadius;
   Real m_fJitter;
   Real m_fGoalTolerance;

   /* Robots and goals */
   std::vector<CFootBotEntity*> m_vecRobots;
   std::vector<CVector2> m_vecGoals;

   /* Metrics */
   std::vector<Real> m_vecArrival;     ///< arrival time of each robot, -1 if not arrived
   std::vector<bool> m_vecInContact;   ///< pairwise contact state, N*N
   UInt32 m_unCollisions;              ///< number of contact events
   Real m_fMinDist;                    ///< minimum center-to-center distance seen
   bool m_bSummaryWritten;

   /* Output */
   std::string m_strLogFile;
   std::string m_strSummaryFile;
   std::string m_strTrajFile;
   std::ofstream m_cLog;
   std::ofstream m_cTraj;
};

#endif
