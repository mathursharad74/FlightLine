from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Source/Flightline/FlightlineCityScenery.cpp';s=p.read_text(encoding='utf-8-sig');s=s.replace('if(!FParse::Param(FCommandLine::Get(),TEXT("FlightlineCityReview")))return;', 'const bool Town=FParse::Param(FCommandLine::Get(),TEXT("FlightlineTownReview"));if(!Town&&!FParse::Param(FCommandLine::Get(),TEXT("FlightlineCityReview")))return;')
a=s.index(' if(!ReviewCamera){');z=s.index('\n if(AgeSeconds>20)',a)
s=s[:a]+''' if(!ReviewCamera){ReviewCamera=GetWorld()->SpawnActor<ACameraActor>();ReviewCamera->GetCameraComponent()->SetFieldOfView(75);if(auto* PC=GetWorld()->GetFirstPlayerController())PC->SetViewTarget(ReviewCamera);}
 // Re-evaluate against loaded source terrain, so an elevated rural town is never reviewed from below its hillside.
 float H=0,EyeH=0;const double DE=Town?-1200:-4500,DN=Town?-900:-3500;
 if(auto* T=GetOwner()->FindComponentByClass<UFlightlineTerrainScenery>()){T->TryRenderedHeight(C.E,C.N,H);T->TryRenderedHeight(C.E+DE,C.N+DN,EyeH);}
 const FVector Aim(C.N*100,C.E*100,(H+40)*100),Eye((C.N+DN)*100,(C.E+DE)*100,FMath::Max(double(H)+(Town?490:1340),double(EyeH)+200)*100);ReviewCamera->SetActorLocation(Eye);ReviewCamera->SetActorRotation((Aim-Eye).Rotation());
''' +s[z:];p.write_text(s,encoding='utf-8')
