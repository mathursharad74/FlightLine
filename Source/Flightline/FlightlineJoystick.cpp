#include "FlightlineJoystick.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "HAL/PlatformProcess.h"
#include "HAL/FileManager.h"
#include "Misc/ScopeLock.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include <atomic>
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
THIRD_PARTY_INCLUDES_START
#include <Windows.h>
#include <mmsystem.h>
THIRD_PARTY_INCLUDES_END
#include "Windows/HideWindowsPlatformTypes.h"
#endif

float FFlightlineJoystickMapping::Unit(double V,double Lo,double Hi)
{
 return FMath::IsFinite(V)&&FMath::IsFinite(Lo)&&FMath::IsFinite(Hi)&&Hi>Lo ? float(FMath::Clamp((V-Lo)/(Hi-Lo),0.,1.)) : 0.f;
}
float FFlightlineJoystickMapping::Centered(double V,double Lo,double Hi,double C,float D)
{
 if(!FMath::IsFinite(V)||!FMath::IsFinite(C)||!FMath::IsFinite(Lo)||!FMath::IsFinite(Hi)||C<=Lo||C>=Hi||!FMath::IsFinite(D)||D<0||D>=1)return 0;
 const double N=FMath::Clamp(V>=C?(V-C)/(Hi-C):(V-C)/(C-Lo),-1.,1.);
 return FMath::Abs(N)<=D?0.f:float(FMath::Sign(N)*(FMath::Abs(N)-D)/(1-D));
}
void FFlightlineJoystickMapping::MakeSafe(FFlightlineJoystickSample& S)
{
 if(!S.bConnected||!S.bSupported||!FMath::IsFinite(S.AgeSeconds)||S.AgeSeconds<0||S.AgeSeconds>.25)
 {S.bConnected=false;S.Roll=S.Pitch=S.Yaw=S.Throttle=0;S.Buttons=0;S.POV=-1;}
}

class FFlightlineJoystickWorker : public FRunnable
{
public:
 FCriticalSection Mutex;
 FFlightlineJoystickSample Latest;
 double LastSuccess=-1;
 double Centers[3]={.5,.5,.5};
 bool bCalibrated=false;
 std::atomic<bool> Quit{false};
 FRunnableThread* Thread=nullptr;
 FString CalibrationFile;
 FFlightlineJoystickWorker()
 {
  CalibrationFile=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Controls/Logitech046D-C215-center.txt"));
  FString Text;
  if(FFileHelper::LoadFileToString(Text,*CalibrationFile))
  {
   TArray<FString> Parts;Text.ParseIntoArrayWS(Parts);
   if(Parts.Num()==4&&Parts[0]==TEXT("v1"))
   {
    double V[3];bool Valid=true;
    for(int I=0;I<3;++I)Valid=LexTryParseString(V[I],*Parts[I+1])&&FMath::IsFinite(V[I])&&V[I]>.1&&V[I]<.9&&Valid;
    if(Valid){for(int I=0;I<3;++I)Centers[I]=V[I];bCalibrated=true;}
   }
  }
 }
 void Start(){Thread=FRunnableThread::Create(this,TEXT("FlightlineJoystickUSB"),0,TPri_BelowNormal);}
 ~FFlightlineJoystickWorker(){Quit=true;if(Thread){Thread->WaitForCompletion();delete Thread;}}
 virtual void Stop() override {Quit=true;}
 FFlightlineJoystickSample Sample()
 {
  FScopeLock Lock(&Mutex);auto S=Latest;S.AgeSeconds=LastSuccess<0?DBL_MAX:FPlatformTime::Seconds()-LastSuccess;
  FFlightlineJoystickMapping::MakeSafe(S);return S;
 }
 bool Calibrate()
 {
  double C[3];
  {FScopeLock Lock(&Mutex);
   if(!Latest.bConnected||!Latest.bSupported||LastSuccess<0||FPlatformTime::Seconds()-LastSuccess>.25)return false;
   C[0]=Latest.RawX;C[1]=Latest.RawY;C[2]=Latest.RawR;
   for(double V:C)if(!FMath::IsFinite(V)||V<=.1||V>=.9)return false;
   for(int I=0;I<3;++I)Centers[I]=C[I];bCalibrated=true;
  }
  IFileManager::Get().MakeDirectory(*FPaths::GetPath(CalibrationFile),true);
  return FFileHelper::SaveStringToFile(FString::Printf(TEXT("v1 %.9f %.9f %.9f\n"),C[0],C[1],C[2]),*CalibrationFile);
 }
 virtual uint32 Run() override
 {
#if PLATFORM_WINDOWS
  int32 Slot=-1,Misses=0;JOYCAPSW Caps={};double NextScan=0;uint32 Generation=0;
  while(!Quit.load())
  {
   const double Begin=FPlatformTime::Seconds();
   if(Slot<0&&Begin>=NextScan)
   {
    NextScan=Begin+1.;
    for(UINT I=0;I<joyGetNumDevs()&&!Quit.load();++I)
    {
     JOYCAPSW Candidate={};JOYINFOEX Probe={};Probe.dwSize=sizeof(Probe);Probe.dwFlags=JOY_RETURNALL;
     if(joyGetDevCapsW(I,&Candidate,sizeof(Candidate))==JOYERR_NOERROR&&Candidate.wMid==0x046D&&Candidate.wPid==0xC215&&
        Candidate.wXmax>Candidate.wXmin&&Candidate.wYmax>Candidate.wYmin&&Candidate.wZmax>Candidate.wZmin&&Candidate.wRmax>Candidate.wRmin&&
        (Candidate.wCaps&(JOYCAPS_HASZ|JOYCAPS_HASR))==(JOYCAPS_HASZ|JOYCAPS_HASR)&&joyGetPosEx(I,&Probe)==JOYERR_NOERROR)
     {Caps=Candidate;Slot=int32(I);Misses=0;++Generation;break;}
    }
   }
   FFlightlineJoystickSample S;
   bool Success=false;
   if(Slot>=0)
   {
    JOYINFOEX P={};P.dwSize=sizeof(P);P.dwFlags=JOY_RETURNALL;
    if(joyGetPosEx(UINT(Slot),&P)==JOYERR_NOERROR)
    {
     S.bConnected=S.bSupported=true;S.DeviceId=Slot;S.ConnectionId=Generation;S.VendorId=Caps.wMid;S.ProductId=Caps.wPid;S.Name=TEXT("Logitech Extreme 3D Pro");
     S.RawX=FFlightlineJoystickMapping::Unit(P.dwXpos,Caps.wXmin,Caps.wXmax);
     S.RawY=FFlightlineJoystickMapping::Unit(P.dwYpos,Caps.wYmin,Caps.wYmax);
     S.RawZ=FFlightlineJoystickMapping::Unit(P.dwZpos,Caps.wZmin,Caps.wZmax);
     S.RawR=FFlightlineJoystickMapping::Unit(P.dwRpos,Caps.wRmin,Caps.wRmax);
     double C[3];{FScopeLock Lock(&Mutex);for(int I=0;I<3;++I)C[I]=Centers[I];}
     S.Roll=FFlightlineJoystickMapping::Centered(S.RawX,0,1,C[0]);
     S.Pitch=FFlightlineJoystickMapping::Centered(S.RawY,0,1,C[1]);
     S.Yaw=FFlightlineJoystickMapping::Centered(S.RawR,0,1,C[2]);
     S.Throttle=1-S.RawZ;S.Buttons=P.dwButtons;
     S.POV=P.dwPOV<=35999?int32(P.dwPOV):-1;Success=true;Misses=0;
    }
    else if(++Misses>=3){Slot=-1;NextScan=Begin+.25;}
   }
   S.PollMilliseconds=(FPlatformTime::Seconds()-Begin)*1000.;
   // A short driver miss should neither discard the device nor replay button
   // edges. The existing age limit still rejects a stalled polling worker.
   {FScopeLock Lock(&Mutex);if(Success||Slot<0)Latest=MoveTemp(S);if(Success)LastSuccess=FPlatformTime::Seconds();}
   FPlatformProcess::SleepNoStats(float(FMath::Max(0.,.01-(FPlatformTime::Seconds()-Begin))));
  }
#endif
  return 0;
 }
};

UFlightlineJoystick::UFlightlineJoystick(){PrimaryComponentTick.bCanEverTick=false;}
UFlightlineJoystick::~UFlightlineJoystick()=default;
void UFlightlineJoystick::BeginPlay(){Super::BeginPlay();Worker=MakeShared<FFlightlineJoystickWorker>();Worker->Start();}
void UFlightlineJoystick::EndPlay(const EEndPlayReason::Type Reason){Worker.Reset();Super::EndPlay(Reason);}
FFlightlineJoystickSample UFlightlineJoystick::GetSample() const{return Worker?Worker->Sample():FFlightlineJoystickSample();}
bool UFlightlineJoystick::CalibrateCenter(){return Worker&&Worker->Calibrate();}
