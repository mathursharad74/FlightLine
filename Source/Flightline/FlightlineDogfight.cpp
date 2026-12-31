#include "FlightlineRouteGuides.h"
#include "FlightlineMountainNavigation.h"
#include "FlightlineDogfight.h"
#include "FlightlinePawn.h"
#include "FlightlineMiniMap.h"
#include "FlightlineEnemyF16.h"
#include "FlightlineJoystick.h"
#include "Components/StaticMeshComponent.h"
#include "Components/LineBatchComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

bool FFlightlineDuel::SweptHit(const FVector& A,const FVector& B,const FVector& TA,const FVector& TB,double Radius){
 const FVector Rel=A-TA,Change=(B-A)-(TB-TA);
 const double T=FMath::Clamp(-FVector::DotProduct(Rel,Change)/FMath::Max(Change.SizeSquared(),1.e-12),0.,1.);
 return (Rel+T*Change).SizeSquared()<=Radius*Radius;
}

void FFlightlineDuel::AdvanceRound(FShot& S,double Dt,const FVector& Wind,double Density){
 const double Drag=3.7e-6*FMath::Clamp(Density/1.225,.12,1.5);
 auto Acceleration=[&](const FVector& V){const FVector Air=V-Wind;return FVector(0,0,-980.665)-Air*(Drag*Air.Size());};
 const FVector Mid=S.Velocity+Acceleration(S.Velocity)*(.5*Dt);
 S.Position+=Mid*Dt;S.Distance+=Mid.Size()*Dt;S.Velocity+=Acceleration(Mid)*Dt;
}

FVector FFlightlineDuel::LeadAim(const FVector& Player,const FVector& Velocity,const FVector& Target,const FVector& TargetVelocity,const FVector& Wind,double Density,const FVector& TargetAcceleration){
 const FVector Delta=Target-Player;const double Range=Delta.Size();FVector Aim=Delta.GetSafeNormal();if(Range<100||Range>160000)return Aim;
 // Find the closest approach of the same numerical round used by the game;
 // correct direction by the observed miss and repeat. No snapping projectiles.
 for(int Iteration=0;Iteration<4;++Iteration){
  FShot Shot{Muzzle(Player,Aim),Velocity+Aim*MuzzleSpeed,1.8f,false};
  double Best=DBL_MAX;FVector Error=FVector::ZeroVector;
  for(int I=1;I<=216;++I){const double Step=1./120,Age=I*Step;const FVector Old=Shot.Position;AdvanceRound(Shot,Step,Wind,Density);
   const double A=Age-Step;
   const FVector Before=Target+TargetVelocity*A+TargetAcceleration*(.5*A*A)-Old;
   const FVector After=Target+TargetVelocity*Age+TargetAcceleration*(.5*Age*Age)-Shot.Position;
   const FVector Change=After-Before;
   const double Fraction=FMath::Clamp(-FVector::DotProduct(Before,Change)/FMath::Max(Change.SizeSquared(),1.e-10),0.,1.);
   const FVector Miss=Before+Change*Fraction;
   if(Miss.SizeSquared()<Best){Best=Miss.SizeSquared();Error=Miss;}
   else if(I>3&&Fraction==0)break;
  }
  if(Best<2500)break;
  Aim=(Aim+(Error-Aim*FVector::DotProduct(Error,Aim))/Range*.9).GetSafeNormal();
 }
 return Aim;
}

void FFlightlineDuel::StartWave(const FVector& Player,const FVector& Facing,int32 NewWave){
 Wave=NewWave;Phase=EPhase::Engaged;EnemyHP=100;EnemyCooldown=2;PlayerCooldown=0;BreakTime=0;Shots.Reset();PreviousPlayer=Player;
 FVector Flat=FVector(Facing.X,Facing.Y,0).GetSafeNormal();if(Flat.IsNearlyZero())Flat=FVector::ForwardVector;
 const FVector Side=FVector::CrossProduct(FVector::UpVector,Flat);
 Enemy=Player+Flat*86000+Side*3400+FVector(0,0,2300);
 Direction=InitialDirection=Flat;EnemySpeed=14200;MaxEnemyHeadingChange=0;
}

void FFlightlineDuel::Step(float Dt,const FVector& Player,const FVector& Facing,bool Fire,double GroundFloor,const FVector& OwnVelocity,const FVector& Wind,double Density){
 if(Phase!=EPhase::Engaged||Dt<=0||!FMath::IsFinite(Dt))return;
 const float Step=FMath::Min(Dt,.05f);Time+=Step;PlayerCooldown-=Step;EnemyCooldown-=Step;BreakTime=FMath::Max(0.f,BreakTime-Step);
 const FVector Before=Enemy,ToPilot=Player-Enemy;const double Range=ToPilot.Size();
 if(Range<23500&&BreakTime<=0)BreakTime=2.6f;
 // Brief pre-merge weave leaves a newcomer time to read the radar and aim.
 constexpr float InitialPass=9.5f;
 FVector Desired=Time<InitialPass?Direction:ToPilot.GetSafeNormal();
 if(Time>=1.4f&&Time<InitialPass){const float T=Time-1.4f;const double Weave=FMath::DegreesToRadians(5.*FMath::Sin(T*.76));Desired=FQuat(FVector::UpVector,Weave).RotateVector(InitialDirection);Desired.Z=.014*FMath::Sin(T*.92);}
 if(BreakTime>0){const double Sign=Wave%2?1.:-1.;Desired=(Direction+Sign*FVector::CrossProduct(FVector::UpVector,Direction)*.8+FVector(0,0,.2)).GetSafeNormal();}
 if(Enemy.Z<GroundFloor+18000)Desired.Z=FMath::Max(.24,Desired.Z);
 Desired.Z=FMath::Clamp(Desired.Z,-.54,.54);Desired.Normalize();
 if(!Desired.IsNearlyZero()){
  const double Angle=FMath::Acos(FMath::Clamp(FVector::DotProduct(Direction,Desired),-1.,1.));
  if(Angle>1.e-5){const double Fraction=FMath::Min(1.,double(Step)*(.34+.045*Wave)/Angle);Direction=FQuat::Slerp(FQuat::Identity,FQuat::FindBetweenNormals(Direction,Desired),Fraction).RotateVector(Direction).GetSafeNormal();}
 }
 EnemySpeed=FMath::FInterpTo(EnemySpeed,Range>140000?18300.f+Wave*500:14300.f+Wave*600,Step,.42f);
 Enemy+=Direction*(EnemySpeed*Step);Enemy.Z=FMath::Max(Enemy.Z,GroundFloor);
 MaxEnemyHeadingChange=FMath::Max(MaxEnemyHeadingChange,FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Direction,InitialDirection),-1.,1.))));

 if(Fire&&Ammo>0&&PlayerCooldown<=0){
  const FVector Launch=OwnVelocity+Facing*MuzzleSpeed;Shots.Add({Muzzle(Player,Facing),Launch,1.8f,false});
  LastInheritedVelocity=OwnVelocity;LastMuzzleSpeed=(Launch-OwnVelocity).Size();--Ammo;++PlayerShots;PlayerCooldown=.083f;
 }
 if(EnemyCooldown<=0&&Range<92000&&Range>5500&&FVector::DotProduct(Direction,ToPilot.GetSafeNormal())>.994){
  const FVector Aim=(Direction+FVector(.015*FMath::Sin(Time*7.3),.020*FMath::Sin(Time*5.1),.018*FMath::Cos(Time*4.6))).GetSafeNormal();
  Shots.Add({Muzzle(Enemy,Direction),Direction*EnemySpeed+Aim*MuzzleSpeed,1.65f,true});EnemyCooldown=.56f;
 }
 const int Substeps=FMath::Max(1,FMath::CeilToInt(Step*120.f));
 for(int32 I=Shots.Num()-1;I>=0;--I){auto& S=Shots[I];bool Hit=false;
  for(int K=0;K<Substeps&&!Hit;++K){const FVector Old=S.Position;AdvanceRound(S,Step/Substeps,Wind,Density);
   const double A=double(K)/Substeps,B=double(K+1)/Substeps;
   Hit=S.bHostile?SweptHit(Old,S.Position,FMath::Lerp(PreviousPlayer,Player,A),FMath::Lerp(PreviousPlayer,Player,B),350):SweptHit(Old,S.Position,FMath::Lerp(Before,Enemy,A),FMath::Lerp(Before,Enemy,B),370);
  }
  if(Hit){if(S.bHostile){PlayerHP=FMath::Max(0.f,PlayerHP-14);++EnemyHits;}else{EnemyHP=FMath::Max(0.f,EnemyHP-26);++PlayerHits;}}
  S.Life-=Step;if(Hit||S.Life<=0||S.Position.Z<0)Shots.RemoveAtSwap(I,EAllowShrinking::No);
 }
 PreviousPlayer=Player;
 if(PlayerHP<=0){Phase=EPhase::Lost;Shots.Reset();}
 else if(EnemyHP<=0){Phase=EPhase::Won;Shots.Reset();}
}

void UFlightlineDogfight::Arm(){Stop();Duel.Phase=FFlightlineDuel::EPhase::Waiting;}
void UFlightlineDogfight::Stop(){if(IsValid(Opponent))Opponent->Destroy();Opponent=nullptr;if(IsValid(TracerLines))TracerLines->DestroyComponent();TracerLines=nullptr;Duel=FFlightlineDuel();EnemyTravel=0;bContact=bLocked=bHadTrack=bRadarBlip=bDrewTracer=false;RadarAzimuth=RadarRangeKm=LeadAge=0;RadarScaleKm=MinRadarScaleKm=5;AimDirection=FVector::ForwardVector;PreviousTrackVelocity=TrackAcceleration=FVector::ZeroVector;}
bool UFlightlineDogfight::ToggleLock(){if(bLocked){bLocked=false;return false;}if(!bContact)return false;bLocked=true;LeadAge=1;return true;}
bool FFlightlineDuel::RadarDetects(const FVector& Local,float& Azimuth,float& RangeKm){
 RangeKm=Local.Size()/100000;Azimuth=FMath::RadiansToDegrees(FMath::Atan2(Local.Y,Local.X));
 return Local.X>0&&FMath::Abs(Azimuth)<=60&&FMath::Abs(FMath::Atan2(Local.Z,Local.Size2D()))<=FMath::DegreesToRadians(35.)&&RangeKm<=5;
}
bool FFlightlineDuel::RadarScope(const FVector& Relative,double Heading,float& Bearing,float& RangeKm){
 const FVector Local=FRotator(0,Heading,0).UnrotateVector(Relative);
 Bearing=FMath::RadiansToDegrees(FMath::Atan2(Local.Y,Local.X));RangeKm=Relative.Size()/100000;
 return RangeKm<=5.f;
}
int32 FFlightlineDuel::SelectRadarScale(int32 Current,float RangeKm,bool Contact){
 if(!Contact||!FMath::IsFinite(RangeKm)||RangeKm<0)return 5;
 // Widen before the blip reaches the edge. Separate thresholds avoid chatter.
 if(RangeKm<.83f||(Current==1&&RangeKm<.96f))return 1;
 if(RangeKm<1.65f||(Current<=2&&RangeKm<1.95f))return 2;
 return 5;
}
bool FFlightlineDuel::TracerSegment(const FShot& Shot,FVector& Tail){
 // Do not extend a new trail behind the muzzle or paint the launch flash on the canopy.
 const double Length=FMath::Clamp(Shot.Distance-300.,0.,1250.);
 if(Length<60)return false;
 Tail=Shot.Position-Shot.Velocity.GetSafeNormal()*Length;
 return true;
}
void UFlightlineDogfight::UpdateTracers(bool Visible){
 if(TracerLines)TracerLines->Flush();
 if(!Visible||Duel.Shots.IsEmpty())return;
 TArray<FBatchedLine,TInlineAllocator<40>> Lines;
 for(const auto& S:Duel.Shots){FVector Tail;if(FFlightlineDuel::TracerSegment(S,Tail))
  Lines.Emplace(Tail,S.Position,S.bHostile?FLinearColor(1,.14f,.045f):FLinearColor(1,.75f,.25f),-1.f,3.5f,SDPG_World);}
 if(Lines.IsEmpty())return;
 if(!TracerLines){TracerLines=NewObject<ULineBatchComponent>(GetOwner());TracerLines->RegisterComponent();}
 TracerLines->DrawLines(MakeArrayView(Lines));
 bDrewTracer=true;
}
void UFlightlineDogfight::UpdateTrack(float Dt,const FVector& Velocity,const FVector& Wind,double Density){
 const FVector P=GetOwner()->GetActorLocation(),Local=GetOwner()->GetActorQuat().UnrotateVector(Duel.Enemy-P);
 bRadarBlip=FFlightlineDuel::RadarScope(Duel.Enemy-P,GetOwner()->GetActorRotation().Yaw,RadarAzimuth,RadarRangeKm);
 RadarScaleKm=FFlightlineDuel::SelectRadarScale(RadarScaleKm,RadarRangeKm,bRadarBlip);
 MinRadarScaleKm=FMath::Min(MinRadarScaleKm,RadarScaleKm);
 float LockBearing,LockRange;
 bContact=FFlightlineDuel::RadarDetects(Local,LockBearing,LockRange);
 if(!bContact){bLocked=bHadTrack=false;TrackAcceleration=FVector::ZeroVector;return;}
 const FVector TrackVelocity=Duel.Direction*Duel.EnemySpeed;
 if(bHadTrack&&Dt>.001f){const FVector Instant=((TrackVelocity-PreviousTrackVelocity)/Dt).GetClampedToMaxSize(2400);TrackAcceleration=FMath::Lerp(TrackAcceleration,Instant,1.-FMath::Exp(-Dt*11.));}
 bHadTrack=true;PreviousTrackVelocity=TrackVelocity;
 LeadAge+=Dt;if(bLocked&&LeadAge>=.024f){LeadAge=0;AimDirection=FFlightlineDuel::LeadAim(P,Velocity,Duel.Enemy,TrackVelocity,Wind,Density,TrackAcceleration);}
}
void UFlightlineDogfight::Update(float Dt,bool Ready,bool Paused,bool Fire,double Floor,const FVector& Velocity,const FVector& Wind,double Density){
 if(!Ready||!GetOwner()){UpdateTracers(false);return;}
 const FVector P=GetOwner()->GetActorLocation(),F=GetOwner()->GetActorForwardVector();
 if(Duel.Phase==FFlightlineDuel::EPhase::Waiting){Duel.StartWave(P,F,1);BuildOpponent();}
 if(Duel.Phase!=FFlightlineDuel::EPhase::Engaged){bContact=bLocked=bRadarBlip=false;UpdateTracers(false);if(IsValid(Opponent))Opponent->SetActorHiddenInGame(true);return;}
 if(Paused){UpdateTracers(false);UpdateTrack(Dt,Velocity,Wind,Density);return;}
 const FVector Before=Duel.Enemy,BeforeDir=Duel.Direction;const int32 BeforeWave=Duel.Wave;
 Duel.Step(Dt,P,F,Fire,Floor,Velocity,Wind,Density);
 UpdateTracers(true);
 if(Duel.Phase==FFlightlineDuel::EPhase::Engaged)UpdateTrack(Dt,Velocity,Wind,Density);else bContact=bLocked=bRadarBlip=false;
 if(Duel.Wave==BeforeWave)EnemyTravel+=FVector::Distance(Before,Duel.Enemy);
 if(IsValid(Opponent)){
  FRotator Pose=Duel.Direction.Rotation();const double Turn=FVector::CrossProduct(BeforeDir,Duel.Direction).Z;
  const float Bank=FMath::Clamp(Turn/FMath::Max(.001f,Dt)*110.,-62.,62.);
  Pose.Roll=FMath::FInterpTo(Opponent->GetActorRotation().Roll,Bank,Dt,5);Opponent->SetActorLocationAndRotation(Duel.Enemy,Pose);Opponent->SetActorHiddenInGame(Duel.Phase!=FFlightlineDuel::EPhase::Engaged);
 }
}

void UFlightlineDogfight::BuildOpponent(){
 if(!GetWorld()||IsValid(Opponent))return;
 FActorSpawnParameters Params;Params.Owner=GetOwner();Opponent=GetWorld()->SpawnActor<AActor>(Duel.Enemy,Duel.Direction.Rotation(),Params);if(!Opponent)return;
 auto* Root=NewObject<USceneComponent>(Opponent);Opponent->SetRootComponent(Root);Root->RegisterComponent();
 Opponent->SetActorLocationAndRotation(Duel.Enemy,Duel.Direction.Rotation());
 FlightlineEnemyF16::Build(Opponent,Root);
}

void AFlightlineDuelHUD::DrawHUD(){
 Super::DrawHUD();if(!Canvas||!PlayerOwner)return;
 const auto* Plane=Cast<AFlightlinePawn>(GetOwningPawn());const auto* Combat=Plane?Plane->FindComponentByClass<UFlightlineDogfight>():nullptr;
 if(Plane&&!Plane->IsVRRequested())if(auto* Guide=Plane->FindComponentByClass<UFlightlineRouteGuides>())Guide->DrawGuideHUD(Canvas);
 if(Plane&&!Plane->IsVRRequested())if(auto* Map=Plane->FindComponentByClass<UFlightlineMiniMap>())Map->Draw(Canvas,Plane->HeadingDegrees);
 if(Plane&&!Plane->IsVRRequested()&&FParse::Param(FCommandLine::Get(),TEXT("FlightlineMountWashingtonNavigation"))){
  const auto Nav=FlightlineMountainNavigation::Evaluate(Plane->GetActorLocation(),Plane->HeadingDegrees);
  if(Nav.Valid){
   const float W=Canvas->ClipX,H=Canvas->ClipY;const FLinearColor Cyan(.24f,1.f,1.f),White(.95f,.98f,1.f);const float X=FMath::Max(20.f,W-355),Y=FMath::Min(FMath::Clamp(W*.17f,170.f,250.f)+138,H-110);
   DrawRect(FLinearColor(0,0,0,.78f),X-9,Y-6,340,91);
   DrawText(TEXT("MT WASHINGTON, NH"),Cyan,X,Y,GEngine->GetSmallFont(),1.25f);
   DrawText(FString::Printf(TEXT("BRG %03d T  |  %.1f NM"),FMath::RoundToInt(Nav.Bearing)%360,Nav.RangeNM),Cyan,X,Y+22,GEngine->GetSmallFont(),1.15f);
   DrawText(FlightlineMountainNavigation::Instruction(Nav),White,X,Y+43,GEngine->GetSmallFont(),1.25f);
   DrawText(TEXT("SUGGESTED CRUISE 10,000 FT MSL"),Cyan,X,Y+66,GEngine->GetSmallFont(),.97f);
   FVector2D P;const bool InView=PlayerOwner->ProjectWorldLocationToScreen(Nav.Target,P)&&P.X>36&&P.X<W-220&&P.Y>48&&P.Y<H-190;
   if(InView){
    const float R=12;DrawRect(FLinearColor(0,0,0,.75f),P.X-15,P.Y-15,30,30);
    DrawLine(P.X-R,P.Y-R,P.X+R,P.Y-R,Cyan,3);DrawLine(P.X+R,P.Y-R,P.X+R,P.Y+R,Cyan,3);DrawLine(P.X+R,P.Y+R,P.X-R,P.Y+R,Cyan,3);DrawLine(P.X-R,P.Y+R,P.X-R,P.Y-R,Cyan,3);
    DrawText(TEXT("MT WASHINGTON"),Cyan,P.X+18,P.Y-10,GEngine->GetSmallFont(),1.15f);
   }else{
    FVector Eye;FRotator View;PlayerOwner->GetPlayerViewPoint(Eye,View);const auto D=FlightlineMountainNavigation::EdgeDirection(View.UnrotateVector(Nav.Target-Eye));
    const FVector2D Center(W*.5,H*.43);const double Scale=FMath::Min(W*.38/FMath::Max(FMath::Abs(D.X),.001),H*.29/FMath::Max(FMath::Abs(D.Y),.001));P=Center+D*Scale;const FVector2D Side(-D.Y,D.X),A=P-D*20+Side*10,B=P-D*20-Side*10;
    DrawLine(A.X,A.Y,P.X,P.Y,Cyan,4);DrawLine(B.X,B.Y,P.X,P.Y,Cyan,4);DrawText(TEXT("MT WASHINGTON"),Cyan,FMath::Clamp(float(P.X-65),20.f,W-190),P.Y+20,GEngine->GetSmallFont(),1.1f);
   }
  }
 }
 if(!Combat||!Combat->IsActive()||Plane->IsVRActive())return;
 const auto& S=Combat->State();const float W=Canvas->ClipX,H=Canvas->ClipY;
 const FLinearColor Green(.30f,1,.57f),Red(1,.28f,.18f),White(.91f,.93f,1);
 FString Status=FString::Printf(TEXT("DOGFIGHT   AIRFRAME %.0f%%   GUN %d   HITS %d"),S.PlayerHP,S.Ammo,S.PlayerHits);
 if(S.Phase==FFlightlineDuel::EPhase::Waiting)Status=TEXT("DOGFIGHT  /  waiting for flight solver");
 if(S.Phase==FFlightlineDuel::EPhase::Won)Status=TEXT("VICTORY  /  F-16 DOWN  /  F5 RESTART");
 if(S.Phase==FFlightlineDuel::EPhase::Lost)Status=TEXT("DEFEAT  /  AIRFRAME LOST  /  F5 RESTART");
 DrawRect(FLinearColor(0,0,0,.65f),18,H-91,520,70);DrawText(Status,White,32,H-83,GEngine->GetSmallFont(),1.18f);
 DrawText(TEXT("TAB Lock   CTRL/trigger Gun   P Pause   F5 Restart   F6 Leave"),White,32,H-50,GEngine->GetSmallFont(),.9f);
 if(S.Phase!=FFlightlineDuel::EPhase::Engaged)return;
 auto ProjectPoint=[&](const FVector& P,FVector2D& Screen){return PlayerOwner->ProjectWorldLocationToScreen(P,Screen)&&Screen.X>0&&Screen.X<W&&Screen.Y>0&&Screen.Y<H;};
 FVector2D Aim;if(ProjectPoint(Plane->GetActorLocation()+Plane->GetActorForwardVector()*95000,Aim)){
  DrawLine(Aim.X-12,Aim.Y,Aim.X-5,Aim.Y,Green,2);DrawLine(Aim.X+5,Aim.Y,Aim.X+12,Aim.Y,Green,2);DrawLine(Aim.X,Aim.Y-9,Aim.X,Aim.Y-4,Green,2);DrawLine(Aim.X,Aim.Y+4,Aim.X,Aim.Y+9,Green,2);
 }
 FVector2D E;const FVector Relative=S.Enemy-Plane->GetActorLocation();
 if(Combat->HasRadarBlip()&&ProjectPoint(S.Enemy,E)){
  const bool Locked=Combat->IsLocked();
  const FLinearColor Marker=Locked?Red:FLinearColor(1,.75f,.29f);
  if(Locked)bDrewLockedTrack=true;
  else{
   FVector Eye;FRotator View;PlayerOwner->GetPlayerViewPoint(Eye,View);
   if(FVector::DotProduct(View.Vector(),Plane->GetActorForwardVector())<.965)bDrewOffAxisSearchTrack=true;
  }
  const float R=FMath::Clamp(H*.016f,10.f,22.f);
  const FVector2D Corners[]={E+FVector2D(-R,0),E+FVector2D(0,-R),E+FVector2D(R,0),E+FVector2D(0,R)};
  for(int I=0;I<4;++I){const auto A=Corners[I],B=Corners[(I+1)%4];DrawLine(A.X,A.Y,B.X,B.Y,FLinearColor(0,0,0,.85f),4);DrawLine(A.X,A.Y,B.X,B.Y,Marker,2);}
  const FString Label=Locked?FString::Printf(TEXT("F-16 LOCK  %.2f km  %.0f%%"),Combat->RangeKm(),S.EnemyHP):FString::Printf(TEXT("F-16  %.2f km"),Combat->RangeKm());
  DrawText(Label,Marker,E.X+R+4,E.Y+3,GEngine->GetSmallFont());
 }else if(Combat->IsLocked()){
  FRotator View;FVector Eye;PlayerOwner->GetPlayerViewPoint(Eye,View);const auto Local=View.UnrotateVector(Relative);const float Angle=FMath::RadiansToDegrees(FMath::Atan2(Local.Y,Local.X));
  DrawText(FString::Printf(TEXT("BANDIT %s %.0f deg   %.2f km"),Angle>=0?TEXT("RIGHT"):TEXT("LEFT"),FMath::Abs(Angle),Relative.Size()/100000),Red,W*.44f,58,GEngine->GetSmallFont(),1.25f);
 }
 if(Combat->IsLocked()){
  FVector2D Lead;if(ProjectPoint(Plane->GetActorLocation()+Combat->LeadDirection()*95000,Lead)){
   bDrewLeadCue=true;
   DrawLine(Lead.X-9,Lead.Y-9,Lead.X+9,Lead.Y-9,Green,1.5);DrawLine(Lead.X+9,Lead.Y-9,Lead.X+9,Lead.Y+9,Green,1.5);
   DrawLine(Lead.X+9,Lead.Y+9,Lead.X-9,Lead.Y+9,Green,1.5);DrawLine(Lead.X-9,Lead.Y+9,Lead.X-9,Lead.Y-9,Green,1.5);
  }
 }else DrawText(Combat->HasContact()?TEXT("RADAR CONTACT  /  TAB LOCK"):Combat->HasRadarBlip()?TEXT("F-16 ON RADAR  /  TURN TO LOCK"):TEXT("RADAR SEARCH  /  CHECK LEFT DISPLAY"),Green,32,H-119,GEngine->GetSmallFont());
}

void AFlightlinePawn::StartDogfight(){
 if(!Dogfight||IsMenuOpen())return;
 ResetAircraft(false);Dogfight->Arm();bLooking=false;SetMouseReleased(true);
}
void AFlightlinePawn::StopDogfight(){if(Dogfight)Dogfight->Stop();}
void AFlightlinePawn::LockDogfightTarget(){if(Dogfight&&!IsMenuOpen())Dogfight->ToggleLock();}
bool AFlightlinePawn::DriveDogfightTestPilot(float Dt){
 bJoystickBrakes=false;
 if(DogfightValidationAge<3.4f)TargetHeadYaw=25;
 else if(DogfightValidationAge<4)TargetHeadYaw=0;
 if(!bReady||!Dogfight)return false;
 if(Dogfight->HasContact()&&!Dogfight->IsLocked()&&DogfightValidationAge<4)bDogfightSawSearch=true;
 if(DogfightValidationAge>=4&&Dogfight->HasContact()&&!Dogfight->IsLocked())LockDogfightTarget();
 if(!Dogfight->IsLocked())return false;
 bDogfightSawLock=true;
 const FVector Lead=Dogfight->LeadDirection();const FRotator Aim=Lead.Rotation();
 const float YawError=FMath::FindDeltaAngleDegrees(HeadingDegrees,Aim.Yaw);
 const float Bank=FMath::Clamp(YawError*6.4f,-47.f,47.f);
 const float AimError=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Lead,GetActorForwardVector()),-1.,1.)));
 if(!bPaused){DogfightMinAimError=FMath::Min(DogfightMinAimError,AimError);DogfightMaxRoll=FMath::Max(DogfightMaxRoll,FMath::Abs(RollDegrees));}
 FFlightlineJoystickSample Sample;Sample.bConnected=Sample.bSupported=true;Sample.AgeSeconds=0;Sample.ConnectionId=1;Sample.Name=TEXT("Validation pilot: synthetic joystick");Sample.Throttle=Throttle;
 Sample.Roll=FMath::Clamp((Bank-RollDegrees)*.034f,-.58f,.58f);
 Sample.Pitch=FMath::Clamp((Aim.Pitch-PitchDegrees)*.20+FMath::Abs(RollDegrees)*.001,-.45,.45);
 Sample.Yaw=FMath::Clamp(YawError*.10f,-.23f,.23f);
 const bool Fire=!bPaused&&AimError<.66f&&Dogfight->RangeKm()<1.16f&&Dogfight->RangeKm()>.09f;
 Sample.Buttons=Fire?1u:0u;
 ApplyJoystickSample(Sample,Dt,true,Cast<APlayerController>(GetController()));
 Aileron=JoystickAxes.X;Elevator=JoystickAxes.Y;Rudder=JoystickAxes.Z;
 if(bJoystickBrakes){bDogfightTestFired=true;DogfightTriggerSeconds+=Dt;}
 return Fire;
}

void AFlightlinePawn::TickEnemyShowcase(float Dt){
 if(!Dogfight||Dogfight->State().Phase!=FFlightlineDuel::EPhase::Engaged){EnemyShowcaseAge+=Dt;if(EnemyShowcaseAge>25)FPlatformMisc::RequestExitWithStatus(false,2);return;}
 const auto& S=Dogfight->State();
 auto* PC=Cast<APlayerController>(GetController());if(!PC)return;
 if(!EnemyShowcaseCamera){EnemyShowcaseCamera=GetWorld()->SpawnActor<ACameraActor>();if(!EnemyShowcaseCamera)return;EnemyShowcaseAge=0;
  EnemyShowcaseCamera->GetCameraComponent()->SetFieldOfView(61);PC->SetViewTarget(EnemyShowcaseCamera);if(auto* HUD=PC->GetHUD())HUD->bShowHUD=false;if(GEngine)GEngine->bEnableOnScreenDebugMessages=false;}
 const float Old=EnemyShowcaseAge;EnemyShowcaseAge+=Dt;
 const int Stage=FMath::Clamp(int(EnemyShowcaseAge/4),0,2);
 const FVector Offsets[]={FVector(1340,-1760,540),FVector(180,1860,-420),FVector(-1540,1350,420)};
 const FVector Place=S.Enemy+S.Direction.Rotation().RotateVector(Offsets[Stage]);
 EnemyShowcaseCamera->SetActorLocationAndRotation(Place,(S.Enemy-Place).Rotation());
 const FString Root=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Root,true);
 if(Old<Stage*4+3&&EnemyShowcaseAge>=Stage*4+3){const TCHAR* Labels[]={TEXT("front-quarter"),TEXT("belly"),TEXT("rear-quarter")};FScreenshotRequest::RequestScreenshot(Root/FString::Printf(TEXT("enemy-f16-%s.png"),Labels[Stage]),false,false);}
 if(EnemyShowcaseAge>=12)FPlatformMisc::RequestExit(false);
}
void AFlightlinePawn::TickDogfightValidation(float Dt){
 const float Prev=DogfightValidationAge;DogfightValidationAge+=Dt;
 const FString Root=FPaths::ProjectSavedDir()/TEXT("Validation");
 if(Prev<3&&DogfightValidationAge>=3){IFileManager::Get().MakeDirectory(*Root,true);FScreenshotRequest::RequestScreenshot(Root/TEXT("dogfight-radar-search.png"),true,false);}
 if(Prev<6&&DogfightValidationAge>=6){IFileManager::Get().MakeDirectory(*Root,true);FScreenshotRequest::RequestScreenshot(Root/TEXT("dogfight-contact.png"),true,false);}
 if(Prev<13&&DogfightValidationAge>=13)FScreenshotRequest::RequestScreenshot(Root/TEXT("dogfight-flight.png"),true,false);
 if(DogfightValidationAge<24&&Dogfight->State().Phase!=FFlightlineDuel::EPhase::Won)return;
 if(DogfightValidationAge<14)return;
 const auto& S=Dogfight->State();const bool Victory=S.Phase==FFlightlineDuel::EPhase::Won;
 const auto* PC=Cast<APlayerController>(GetController());const auto* HUD=PC?Cast<AFlightlineDuelHUD>(PC->GetHUD()):nullptr;
 const bool VisibleLock=HUD&&HUD->DrewLockedTrack(),VisibleLead=HUD&&HUD->DrewLeadCue(),VisibleTracer=Dogfight->DrewTracer();
 const bool OffAxisTrack=HUD&&HUD->DrewOffAxisSearchTrack();
 const bool Passed=bReady&&SolverTime>5&&bDogfightSawSearch&&bDogfightSawLock&&OffAxisTrack&&Dogfight->MinimumScopeKm()==1&&VisibleLock&&VisibleLead&&VisibleTracer&&bDogfightTestFired&&S.PlayerShots>=4&&Victory&&DogfightMaxRoll>1&&S.MaxEnemyHeadingChange>2&&S.LastInheritedVelocity.Size()>10000&&FMath::Abs(S.LastMuzzleSpeed-FFlightlineDuel::MuzzleSpeed)<.1;
 auto J=MakeShared<FJsonObject>();J->SetBoolField(TEXT("passed"),Passed);J->SetBoolField(TEXT("solver_ready"),bReady);J->SetNumberField(TEXT("solver_seconds"),SolverTime);
 J->SetNumberField(TEXT("enemy_travel_m"),Dogfight->EnemyTravelMeters());J->SetNumberField(TEXT("rounds_remaining"),S.Ammo);J->SetNumberField(TEXT("rounds_fired"),S.PlayerShots);J->SetNumberField(TEXT("player_hits"),S.PlayerHits);J->SetNumberField(TEXT("enemy_hits"),S.EnemyHits);
 J->SetBoolField(TEXT("search_detected"),bDogfightSawSearch);J->SetBoolField(TEXT("lock_acquired"),bDogfightSawLock);J->SetBoolField(TEXT("synthetic_trigger_used"),bDogfightTestFired);J->SetBoolField(TEXT("victory"),Victory);
 J->SetBoolField(TEXT("hud_track_drawn"),VisibleLock);J->SetBoolField(TEXT("hud_lead_drawn"),VisibleLead);
 J->SetBoolField(TEXT("unlocked_diamond_drawn_while_looking_aside"),OffAxisTrack);J->SetNumberField(TEXT("closest_radar_scale_km"),Dogfight->MinimumScopeKm());
 J->SetBoolField(TEXT("tracer_drawn"),VisibleTracer);
 J->SetNumberField(TEXT("max_enemy_heading_change_deg"),S.MaxEnemyHeadingChange);
 J->SetNumberField(TEXT("trigger_held_seconds"),DogfightTriggerSeconds);J->SetNumberField(TEXT("min_aim_error_deg"),DogfightMinAimError);J->SetNumberField(TEXT("max_abs_bank_deg"),DogfightMaxRoll);J->SetNumberField(TEXT("inherited_speed_mps"),S.LastInheritedVelocity.Size()/100);J->SetNumberField(TEXT("muzzle_relative_speed_mps"),S.LastMuzzleSpeed/100);
 J->SetStringField(TEXT("scope"),TEXT("Packaged closed-loop player: detects and locks radar, flies JSBSim via synthetic joystick, pulls mapped trigger, wins without hit injection."));
 FString Text;FJsonSerializer::Serialize(J,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*(Root/TEXT("unreal-dogfight.json")));FPlatformMisc::RequestExitWithStatus(false,Passed?0:2);
}
