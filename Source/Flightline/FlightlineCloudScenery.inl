// Compiled through the established joystick translation unit so UBT's cached
// source discovery cannot omit this optional bridge.
#include "FlightlineCloudScenery.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "HAL/PlatformProcess.h"
#include "HAL/FileManager.h"
#include "Misc/ScopeLock.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/DateTime.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "EngineGlobals.h"
#include <atomic>

namespace {
struct FCloudNeed { double Until=0;int32 Priority=1;uint64 Sequence=0; };
class FCloudWorker final:public FRunnable {
public:
 FCriticalSection Mutex;TSet<FString> Available,Absent;TMap<FString,FCloudNeed> Needs;TMap<FString,int32> Leases;
 FVector Position=FVector::ZeroVector,Velocity=FVector::ZeroVector;
 FString Message=TEXT("Cloud: waiting for cache service"),Root,Control;uint64 Sequence=0;int64 SeenGeneration=0;std::atomic<bool> Quit{false};FRunnableThread* Thread=nullptr;
 FCloudWorker(){Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());Control=Root/TEXT(".cloud");Thread=FRunnableThread::Create(this,TEXT("FlightlineCloudControl"),0,TPri_BelowNormal);}
 ~FCloudWorker(){Quit=true;if(Thread){Thread->WaitForCompletion();delete Thread;}}
 uint32 Run()override{
  while(!Quit.load()){
   FString Text;TSharedPtr<FJsonObject> Reply;int64 Size=IFileManager::Get().FileSize(*(Control/TEXT("state.json")));
   if(Size>=0&&Size<=8*1024*1024&&FFileHelper::LoadFileToString(Text,*(Control/TEXT("state.json")))&&FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Reply)&&Reply.IsValid()){
    const TArray<TSharedPtr<FJsonValue>> *Rows=nullptr,*Missing=nullptr;TSet<FString> NewReady,NewAbsent;
    if(Reply->TryGetArrayField(TEXT("ready"),Rows)&&Rows->Num()<=100000)for(auto V:*Rows){FString S;if(V->TryGetString(S))NewReady.Add(S);}
    if(Reply->TryGetArrayField(TEXT("absent"),Missing)&&Missing->Num()<=8192)for(auto V:*Missing){FString S;if(V->TryGetString(S))NewAbsent.Add(S);}
    FString S;Reply->TryGetStringField(TEXT("message"),S);double Bytes=0,Budget=5000000000.,Generation=0;Reply->TryGetNumberField(TEXT("managed_bytes"),Bytes);Reply->TryGetNumberField(TEXT("budget_bytes"),Budget);if(Reply->TryGetNumberField(TEXT("generation"),Generation)&&FMath::IsFinite(Generation)&&Generation>=0&&Generation<1e12)SeenGeneration=int64(Generation);
    {FScopeLock Lock(&Mutex);Swap(Available,NewReady);Swap(Absent,NewAbsent);Message=FString::Printf(TEXT("Scenery cache: %s | %.2f / %.2f GB"),*S,Bytes/1e9,Budget/1e9);}
   }
   auto Demand=MakeShared<FJsonObject>();TArray<FString> Requested,Pinned;TArray<TPair<FString,FCloudNeed>> Sorted;FVector P,V;
   {FScopeLock Lock(&Mutex);const double Now=FPlatformTime::Seconds();for(auto It=Needs.CreateIterator();It;++It)if(It.Value().Until<Now)It.RemoveCurrent();for(auto It:Needs)Sorted.Add(It);for(auto L:Leases)if(L.Value>0)Pinned.Add(L.Key);P=Position;V=Velocity;}
   Sorted.Sort([](const auto& A,const auto& B){return A.Value.Priority!=B.Value.Priority?A.Value.Priority<B.Value.Priority:A.Value.Sequence<B.Value.Sequence;});
   TArray<TSharedPtr<FJsonValue>> Requests,Pins;for(int I=0;I<FMath::Min(4096,Sorted.Num());++I)Requests.Add(MakeShared<FJsonValueString>(Sorted[I].Key));for(const FString& S:Pinned)Pins.Add(MakeShared<FJsonValueString>(S));
   Demand->SetNumberField(TEXT("updated"),double(FDateTime::UtcNow().ToUnixTimestamp()));Demand->SetNumberField(TEXT("seen_generation"),double(SeenGeneration));Demand->SetNumberField(TEXT("pid"),FPlatformProcess::GetCurrentProcessId());Demand->SetArrayField(TEXT("requests"),Requests);Demand->SetArrayField(TEXT("leases"),Pins);Demand->SetNumberField(TEXT("east_m"),P.Y/100);Demand->SetNumberField(TEXT("north_m"),P.X/100);Demand->SetNumberField(TEXT("east_mps"),V.Y/100);Demand->SetNumberField(TEXT("north_mps"),V.X/100);
   FString Serialized;FJsonSerializer::Serialize(Demand,TJsonWriterFactory<>::Create(&Serialized));const FString Temp=Control/TEXT("demands.json.tmp"),Final=Control/TEXT("demands.json");IFileManager::Get().MakeDirectory(*Control,true);
   if(FFileHelper::SaveStringToFile(Serialized,*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))IFileManager::Get().Move(*Final,*Temp,true,true);
   for(int I=0;I<5&&!Quit.load();++I)FPlatformProcess::SleepNoStats(.1f);
  }return 0;
 }
};
TSharedPtr<FCloudWorker,ESPMode::ThreadSafe> CloudWorker;
FCriticalSection CloudLifecycleMutex;
TSharedPtr<FCloudWorker,ESPMode::ThreadSafe> CloudSnapshot(){FScopeLock Lock(&CloudLifecycleMutex);return CloudWorker;}
}
bool FlightlineCloud::Enabled(){return FParse::Param(FCommandLine::Get(),TEXT("FlightlineCloudScenery"));}
bool FlightlineCloud::RelativePath(const FString& Absolute,const FString& ProjectRoot,FString& Out){
 FString Root=FPaths::ConvertRelativePathToFull(ProjectRoot);FPaths::NormalizeDirectoryName(Root);Root+=TEXT("/");FString P=FPaths::ConvertRelativePathToFull(Absolute);FPaths::NormalizeFilename(P);
 if(!P.StartsWith(Root,ESearchCase::IgnoreCase))return false;Out=P.Mid(Root.Len());
 return Out.StartsWith(TEXT("SceneryRuntime/"))&&!Out.Contains(TEXT(".."))&&!Out.Contains(TEXT(":"))&&!Out.Contains(TEXT("%"));
}
bool FlightlineCloud::FitsBudget(int64 C,int64 K,int64 P,int64 I,int64 Limit){if(C<0||K<0||P<0||I<0||Limit<0)return false;int64 Remain=Limit;for(int64 V:{C,K,P,I}){if(V>Remain)return false;Remain-=V;}return true;}
bool FlightlineCloud::SourceImageExists(const FString& Path){
 if(!Enabled())return FPaths::FileExists(Path);
 // Immutable local source-presence metadata, read once during initial catalog
 // construction. No network, no per-frame filesystem lookup or availability wait.
 static const TSet<FString> Known=[](){TSet<FString> Result;FString Text;const FString File=FPaths::ProjectDir()/TEXT("cloud-source-images.json");const int64 Size=IFileManager::Get().FileSize(*File);TSharedPtr<FJsonObject> Json;
  if(Size>=0&&Size<=8*1024*1024&&FFileHelper::LoadFileToString(Text,*File)&&FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Json)&&Json.IsValid()){
   const TArray<TSharedPtr<FJsonValue>>* Images=nullptr;if(Json->TryGetArrayField(TEXT("images"),Images)&&Images->Num()<=100000)for(const auto& V:*Images){FString S;if(V->TryGetString(S)&&S.StartsWith(TEXT("SceneryRuntime/"))&&!S.Contains(TEXT("..")))Result.Add(S);}
  }return Result;}();
 FString Relative;return RelativePath(Path,FPaths::ProjectDir(),Relative)&&Known.Contains(Relative);
}
bool FlightlineCloud::AllowSceneCommit(int32 Lane){if(!Enabled())return true;static FFrameBudget Budget;return Budget.AdmitLane(GFrameCounter,Lane);}
void FlightlineCloud::Initialize(){if(!Enabled())return;FScopeLock Lock(&CloudLifecycleMutex);if(!CloudWorker.IsValid())CloudWorker=MakeShared<FCloudWorker,ESPMode::ThreadSafe>();}
void FlightlineCloud::Shutdown(){TSharedPtr<FCloudWorker,ESPMode::ThreadSafe> Old;{FScopeLock Lock(&CloudLifecycleMutex);Old=MoveTemp(CloudWorker);}Old.Reset();}
void FlightlineCloud::Request(const TArray<FString>& Paths,int32 Priority){
 if(!Enabled())return;auto W=CloudSnapshot();if(!W.IsValid())return;FScopeLock Lock(&W->Mutex);const double Until=FPlatformTime::Seconds()+90;
 for(const auto& P:Paths){if(P.IsEmpty())continue;FString R;if(!RelativePath(P,W->Root,R))continue;auto* N=W->Needs.Find(R);if(!N){if(W->Needs.Num()>=4096)continue;FCloudNeed New;New.Until=Until;New.Priority=Priority;New.Sequence=W->Sequence++;W->Needs.Add(R,New);}else{N->Until=Until;N->Priority=FMath::Min(N->Priority,Priority);}}
}
bool FlightlineCloud::Ready(const TArray<FString>& Paths){
 if(!Enabled())return true;auto W=CloudSnapshot();if(!W.IsValid())return false;Request(Paths,0);FScopeLock Lock(&W->Mutex);
 for(const auto& P:Paths){if(P.IsEmpty())continue;FString R;if(!RelativePath(P,W->Root,R))continue;if(!W->Available.Contains(R)&&!W->Absent.Contains(R))return false;}return true;
}
FlightlineCloud::FLease FlightlineCloud::Pin(const TArray<FString>& Paths){
 if(!Enabled())return nullptr;auto W=CloudSnapshot();if(!W.IsValid())return nullptr;auto Lease=MakeShared<FReadLease,ESPMode::ThreadSafe>();FScopeLock Lock(&W->Mutex);
 for(const auto& P:Paths){FString R;if(!P.IsEmpty()&&RelativePath(P,W->Root,R)){++W->Leases.FindOrAdd(R);Lease->Paths.Add(R);}}return Lease;
}
FlightlineCloud::FReadLease::~FReadLease(){auto W=CloudSnapshot();if(!W.IsValid())return;FScopeLock Lock(&W->Mutex);for(const auto& P:Paths)if(auto* N=W->Leases.Find(P)){if(--*N<=0)W->Leases.Remove(P);}}
void FlightlineCloud::Tick(FVector P,FVector V){if(!Enabled())return;auto W=CloudSnapshot();if(!W.IsValid())return;FScopeLock Lock(&W->Mutex);W->Position=P;W->Velocity=V;}
FString FlightlineCloud::Status(){if(!Enabled())return TEXT("Offline scenery");auto W=CloudSnapshot();if(!W.IsValid())return TEXT("Cloud scenery: waiting for service");FScopeLock Lock(&W->Mutex);return W->Message;}
