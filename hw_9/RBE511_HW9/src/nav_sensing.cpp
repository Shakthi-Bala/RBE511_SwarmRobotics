#include "nav_sensing.h"

/****************************************/
/****************************************/

CNavSensing& CNavSensing::GetInstance() {
   static CNavSensing cInstance;
   return cInstance;
}

/****************************************/
/****************************************/

void CNavSensing::Clear() {
   m_mapStates.clear();
}

/****************************************/
/****************************************/

void CNavSensing::Update(const std::string& str_id, const CVector2& c_pos, Real f_dt) {
   auto it = m_mapStates.find(str_id);
   if(it == m_mapStates.end()) {
      /* First time we see this robot: assume it is still */
      m_mapStates[str_id] = { c_pos, CVector2() };
   }
   else {
      it->second.Velocity = (c_pos - it->second.Position) / f_dt;
      it->second.Position = c_pos;
   }
}

/****************************************/
/****************************************/

bool CNavSensing::GetState(const std::string& str_id, SState& s_state) const {
   auto it = m_mapStates.find(str_id);
   if(it == m_mapStates.end()) return false;
   s_state = it->second;
   return true;
}

/****************************************/
/****************************************/

void CNavSensing::GetNeighbors(const std::string& str_id, std::vector<neighbor_t>& vec_nbrs) const {
   vec_nbrs.clear();
   auto itMe = m_mapStates.find(str_id);
   if(itMe == m_mapStates.end()) return;
   Real fRange2 = m_fRange * m_fRange;
   for(auto it = m_mapStates.begin(); it != m_mapStates.end(); ++it) {
      if(it == itMe) continue;
      if((it->second.Position - itMe->second.Position).SquareLength() > fRange2) continue;
      neighbor_t sN;
      sN.pos.x = it->second.Position.GetX();
      sN.pos.y = it->second.Position.GetY();
      sN.vel.x = it->second.Velocity.GetX();
      sN.vel.y = it->second.Velocity.GetY();
      vec_nbrs.push_back(sN);
   }
}
