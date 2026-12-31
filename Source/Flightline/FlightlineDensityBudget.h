#pragma once
#include "CoreMinimal.h"

// Only optional distant scenery may retreat. Never reduces the original scene.
struct FFlightlineDensityBudget {
 int32 Level=0,Ceiling=4,Retreats=0;
 double BudgetMs=0,NextChange=15;
 double DesktopLimitMs=13.5;
 bool Stereo=false,Initialized=false;
 void Reset(bool InStereo,double Now){Level=0;Ceiling=4;BudgetMs=0;Stereo=InStereo;Initialized=true;NextChange=Now+15;}
 bool Observe(double P95,double Now,int32 Backlog,bool InStereo){
  const int32 Before=Level;
  if(!Initialized||Stereo!=InStereo){Reset(InStereo,Now);return Before!=Level;}
  if(!FMath::IsFinite(P95)||P95<=0)return false;
  if(BudgetMs>0&&P95>BudgetMs&&Level>0){--Level;Ceiling=Level;++Retreats;NextChange=Now+24;return true;}
  if(Now<NextChange)return false;
  if(BudgetMs==0&&Backlog>64)return false;
  if(BudgetMs==0)BudgetMs=FMath::Min(P95*1.025+.1,Stereo?10.5:DesktopLimitMs);
  if(P95>BudgetMs){
   if(Level>0){--Level;Ceiling=Level;++Retreats;NextChange=Now+24;}
   return Before!=Level;
  }
  // Revisit a rejected step only after cooldown and substantial spare capacity.
  // Ordinary frame jitter cannot repeatedly rebuild the same neighborhood.
  if(Ceiling<4&&Backlog<=16&&P95<BudgetMs*.90)++Ceiling;
  if(Level<Ceiling&&Backlog<=64){++Level;NextChange=Now+16;}
  return Before!=Level;
 }
 static double Radius(int32 L){const double R[]={5000,6500,8500,11000,14000};return R[FMath::Clamp(L,0,4)];}
};
