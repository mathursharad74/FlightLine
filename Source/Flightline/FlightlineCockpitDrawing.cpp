#include "FlightlineCockpit.h"
#include "CockpitLayout.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "CanvasTypes.h"

// Original vector faces, arranged from the photo-referenced analog 172 panel.
// Aircraft performance markings remain those of the existing 170B simulation.
void UFlightlineCockpit::DrawFaces(UCanvas* C,int32 W,int32 H)
{
 if(bFighter){DrawFighter(C,W,H);return;}
 const FLinearColor Ink(.006f,.008f,.009f,1), White(.83f,.82f,.74f,1), Gray(.30f,.31f,.29f,1), Orange(.96f,.37f,.07f,1);
 const float OutputScale=float(W)/2048.f;
 FVector2D ActiveCenter=FVector2D::ZeroVector; float ActiveScale=1.f;
 auto MapPoint=[&](FVector2D P){return (ActiveCenter+(P-ActiveCenter)*ActiveScale)*OutputScale;};
 auto Line=[&](FVector2D A,FVector2D B,FLinearColor Col,float Thickness=1.f){C->K2_DrawLine(MapPoint(A),MapPoint(B),Thickness*ActiveScale*OutputScale,Col);};
 auto Text=[&](const FString& S,FVector2D P,float Scale=.65f,FLinearColor Col=FLinearColor(.83f,.82f,.74f,1)){C->K2_DrawText(GEngine->GetSmallFont(),S,MapPoint(P),FVector2D(Scale*ActiveScale*OutputScale),Col,0,FLinearColor::Black,FVector2D::ZeroVector,true,true,false,FLinearColor::Black);};
 auto Point=[](FVector2D O,float R,float D){const float A=FMath::DegreesToRadians(D);return O+FVector2D(FMath::Sin(A)*R,-FMath::Cos(A)*R);};
 auto Poly=[&](const TArray<FVector2D>& P,FLinearColor Col){TArray<FCanvasUVTri> T;for(int32 J=1;J+1<P.Num();++J){FCanvasUVTri V;V.V0_Pos=MapPoint(P[0]);V.V1_Pos=MapPoint(P[J]);V.V2_Pos=MapPoint(P[J+1]);V.V0_UV=V.V1_UV=V.V2_UV=FVector2D::ZeroVector;V.V0_Color=V.V1_Color=V.V2_Color=Col;T.Add(V);}C->K2_DrawTriangle(nullptr,T);};
 auto Disk=[&](FVector2D O,float R,FLinearColor Col){TArray<FVector2D> P;for(int32 J=0;J<96;++J)P.Add(Point(O,R,J*3.75f));Poly(P,Col);};
 auto Rect=[&](FVector2D O,FVector2D Size,FLinearColor Col){Poly({O,O+FVector2D(Size.X,0),O+Size,O+FVector2D(0,Size.Y)},Col);};
 auto Arc=[&](FVector2D O,float R,float A,float B,FLinearColor Col,float Thickness=1.f){for(float D=A;D<B;D+=3)Line(Point(O,R,D),Point(O,R,FMath::Min(D+3,B)),Col,Thickness);};
 auto Hand=[&](FVector2D O,float Angle,float Len,float Width=1.8f){Line(Point(O,8,Angle+180),Point(O,Len,Angle),White,Width);Disk(O,3,White);};
 auto Face=[&](FVector2D O,float R){Disk(O,R,Ink);Arc(O,R-1,0,360,Gray,.7f);};
 // Preserve nominal eight-centimetre gauges while narrowing the cabin mount.
 // Transform coordinates before batching to preserve each face center.
 constexpr float GaugeScale=FlightlineCockpitLayout::GaugeScale;
 auto BeginGauge=[&](FVector2D O){ActiveCenter=O;ActiveScale=GaugeScale;};
 auto EndGauge=[&](){ActiveScale=1.f;};
 const FVector2D AS=FlightlineCockpitLayout::Airspeed,AH=FlightlineCockpitLayout::Attitude,AL=FlightlineCockpitLayout::Altimeter,TC=FlightlineCockpitLayout::Turn,DG=FlightlineCockpitLayout::Heading,VS=FlightlineCockpitLayout::VerticalSpeed;
 for(auto O:{AS,AH,AL,TC,DG,VS}){BeginGauge(O);Face(O,62);EndGauge();}
 // Airspeed: photographed MPH outer scale with a discreet knots subscale.
 BeginGauge(AS);
 Arc(AS,54,52/180.f*330,100/180.f*330,White,3);
 Arc(AS,58,58/180.f*330,140/180.f*330,FLinearColor(.18f,.42f,.16f),3);
 Arc(AS,58,140/180.f*330,160/180.f*330,FLinearColor(.75f,.60f,.08f),3);
 for(int V=0;V<=180;V+=5){float A=V/180.f*330;Line(Point(AS,V%20==0?46:50,A),Point(AS,54,A),White,V%20==0?1.4f:.7f);if(V%20==0)Text(FString::FromInt(V),Point(AS,39,A),.75f);}
 Line(Point(AS,50,160/180.f*330),Point(AS,60,160/180.f*330),FLinearColor(.8f,.08f,.04f),2);
 Text(TEXT("AIRSPEED"),AS+FVector2D(0,15),.52f);Text(TEXT("MPH"),AS+FVector2D(0,25),.55f);
 Text(TEXT("KNOTS"),AS+FVector2D(0,-18),.4f,Gray);
 for(int K=40;K<=120;K+=20)Text(FString::FromInt(K),Point(AS,27,K*1.150779f/180*330),.43f,Gray);
 Hand(AS,GaugeNeedleAngle(0,Values[0]),46);
 EndGauge();
 // Attitude gyro: circularly clipped horizon and bank/pitch ladder.
 BeginGauge(AH);
 const float Bank=FMath::DegreesToRadians(Roll);const FVector2D D(FMath::Cos(Bank),-FMath::Sin(Bank)),N(FMath::Sin(Bank),FMath::Cos(Bank));
 const FVector2D Shift=N*FMath::Clamp(Pitch*1.3f,-45.f,45.f);
 for(int Side:{-1,1}){TArray<FVector2D> P,Clip;for(int J=0;J<96;++J)P.Add(Point(AH,55,J*3.75f));for(int J=0;J<P.Num();++J){auto A=P[J],B=P[(J+1)%P.Num()];double DA=FVector2D::DotProduct(A-AH-Shift,N)*Side,DB=FVector2D::DotProduct(B-AH-Shift,N)*Side;if(DA>=0)Clip.Add(A);if((DA>=0)!=(DB>=0))Clip.Add(A+(B-A)*(DA/(DA-DB)));}Poly(Clip,Side<0?FLinearColor(.18f,.37f,.48f):FLinearColor(.30f,.20f,.12f));}
 // Clip the central line endpoints to the instrument circle at extreme pitch.
 const float HorizonSpan=FMath::Sqrt(FMath::Max(0.f,55.f*55.f-Shift.SizeSquared()));Line(AH+Shift-D*HorizonSpan,AH+Shift+D*HorizonSpan,White,1.3f);
 for(int J=-2;J<=2;++J)if(J){FVector2D O=AH+Shift+N*(J*13.f);if((O-AH).Size()<43){Line(O-D*12,O+D*12,White,.8f);Text(FString::FromInt(FMath::Abs(J)*10),O+D*20,.44f);}}
 for(float A:{-60.f,-30.f,-20.f,-10.f,0.f,10.f,20.f,30.f,60.f})Line(Point(AH,55,A),Point(AH,60,A),White,1);
 Line(AH-FVector2D(36,0),AH-FVector2D(11,0),FLinearColor(.93f,.62f,.16f),2);Line(AH+FVector2D(11,0),AH+FVector2D(36,0),FLinearColor(.93f,.62f,.16f),2);Line(AH-FVector2D(11,0),AH+FVector2D(0,5),FLinearColor(.93f,.62f,.16f),2);Line(AH+FVector2D(0,5),AH+FVector2D(11,0),FLinearColor(.93f,.62f,.16f),2);
 // Altimeter: three independently geared hands, with no invented pressure setting.
 EndGauge();BeginGauge(AL);
 for(int J=0;J<50;++J){float A=J*7.2f;Line(Point(AL,J%5==0?46:51,A),Point(AL,57,A),White,J%5==0?1.4f:.7f);if(J%5==0)Text(FString::FromInt(J/5),Point(AL,38,A),.8f);}
 Text(TEXT("ALT"),AL+FVector2D(0,15),.55f);Text(TEXT("FEET"),AL+FVector2D(0,25),.48f);
 Hand(AL,AltimeterHandAngle(Values[1],100000),49,.8f);Hand(AL,AltimeterHandAngle(Values[1],10000),28,3);Hand(AL,AltimeterHandAngle(Values[1],1000),45,1.8f);
 // Turn coordinator is explicitly a bank cue until rate/slip telemetry is available.
 EndGauge();BeginGauge(TC);
 Text(TEXT("TURN COORD"),TC+FVector2D(0,-33),.49f);Text(TEXT("BANK CUE"),TC+FVector2D(0,19),.45f);Text(TEXT("APPROX"),TC+FVector2D(0,29),.40f,Gray);
 Line(TC+FVector2D(-42,0),TC+FVector2D(-35,0),White,2);Line(TC+FVector2D(35,0),TC+FVector2D(42,0),White,2);
 const float BA=FMath::DegreesToRadians(FMath::Clamp(Roll,-45.f,45.f));FVector2D Wing(FMath::Cos(BA)*30,FMath::Sin(BA)*30);Line(TC-Wing,TC+Wing,White,2);Line(TC,TC+FVector2D(-FMath::Sin(BA)*12,FMath::Cos(BA)*12),White,2);
 // Rotating directional gyro card uses bridge true heading; no magnetic model.
 EndGauge();BeginGauge(DG);
 for(int J=0;J<72;++J){float V=J*5,A=V-Values[9];Line(Point(DG,J%6==0?46:52,A),Point(DG,57,A),White,J%6==0?1.4f:.7f);if(J%6==0){FString Label=J==0?TEXT("N"):J==18?TEXT("E"):J==36?TEXT("S"):J==54?TEXT("W"):FString::FromInt(J/2);Text(Label,Point(DG,37,A),.75f);}}
 Line(DG+FVector2D(0,-60),DG+FVector2D(0,-48),FLinearColor(.96f,.70f,.19f),2);Line(DG+FVector2D(-18,0),DG+FVector2D(18,0),White,1.4f);Line(DG+FVector2D(0,-14),DG+FVector2D(0,19),White,1.4f);Text(TEXT("TRUE"),DG+FVector2D(0,25),.4f,Gray);
 // VSI zero at the left, climb above and descent below.
 EndGauge();BeginGauge(VS);
 for(int J=0;J<=40;++J){float V=-2000+J*100,A=270+V/2000*135;Line(Point(VS,J%5==0?46:52,A),Point(VS,57,A),White,J%5==0?1.4f:.7f);if(J%5==0)Text(FString::FromInt(FMath::Abs((int)V)/100),Point(VS,38,A),.7f);}
 Text(TEXT("VERTICAL"),VS+FVector2D(0,-12),.43f);Text(TEXT("SPEED"),VS+FVector2D(0,-3),.45f);Text(TEXT("100 FT/MIN"),VS+FVector2D(0,22),.4f);Text(TEXT("UP"),VS+FVector2D(23,-23),.42f);Text(TEXT("DN"),VS+FVector2D(23,37),.42f);Hand(VS,GaugeNeedleAngle(4,Values[2]),46);
 // Navigation faces retain OFF flags: no navigation receiver is simulated.
 EndGauge();
 for(const FVector2D O:{FlightlineCockpitLayout::NavUpper,FlightlineCockpitLayout::NavLower}){
  BeginGauge(O);Face(O,62);
  for(int J=0;J<72;++J){float A=J*5;Line(Point(O,J%6==0?47:53,A),Point(O,57,A),White,J%6==0?1.2f:.6f);if(J%6==0)Text(FString::FromInt(J/2),Point(O,39,A),.65f);}
  Line(O+FVector2D(-32,0),O+FVector2D(32,0),Gray,.8f);Line(O+FVector2D(0,-28),O+FVector2D(0,28),Gray,.8f);
  for(int J=-2;J<=2;++J)Disk(O+FVector2D(J*11,0),1.4f,White);
  Text(TEXT("OFF"),O+FVector2D(22,-18),.6f,FLinearColor(.91f,.22f,.08f));
  Text(TEXT("VOR"),O+FVector2D(0,26),.44f,Gray);EndGauge();
 }
 // Original radio artwork. Displays are illustrative and have no receiver logic.
 const FVector2D Stack(1160,260);const FLinearColor RadioCase(.012f,.016f,.018f),Screen(.008f,.019f,.025f),Blue(.27f,.59f,.77f);
 Rect(Stack,FVector2D(330,38),RadioCase);
 Text(TEXT("AUDIO"),Stack+FVector2D(36,11),.41f,Gray);
 for(int I=0;I<7;++I){FVector2D O=Stack+FVector2D(56+I*34,12);Rect(O,FVector2D(24,12),FLinearColor(.036f,.041f,.043f));Text(I==0?TEXT("COM1"):I==1?TEXT("COM2"):I==2?TEXT("NAV1"):I==3?TEXT("NAV2"):I==4?TEXT("ADF"):I==5?TEXT("DME"):TEXT("MKR"),O+FVector2D(12,5),.31f,White);}
 // Dark GPS display with a deliberately empty map and a small demo annunciation.
 const FVector2D GPS(1160,310);Rect(GPS,FVector2D(330,158),RadioCase);Rect(GPS+FVector2D(31,15),FVector2D(268,109),Screen);
 Rect(GPS+FVector2D(32,16),FVector2D(52,107),FLinearColor(.013f,.035f,.052f));
 Text(TEXT("COM"),GPS+FVector2D(56,25),.43f,Blue);Text(TEXT("118.700"),GPS+FVector2D(56,40),.55f,White);
 Text(TEXT("NAV"),GPS+FVector2D(56,65),.43f,Blue);Text(TEXT("110.30"),GPS+FVector2D(56,80),.55f,White);
 Text(TEXT("MAP"),GPS+FVector2D(190,25),.5f,Blue);Text(TEXT("DEMO"),GPS+FVector2D(267,109),.37f,Gray);
 for(int I=0;I<5;++I)Text(I==0?TEXT("CLR"):I==1?TEXT("ENT"):I==2?TEXT("DCT"):I==3?TEXT("FPL"):TEXT("MENU"),GPS+FVector2D(62+I*44,138),.39f,Gray);
 const TCHAR* RadioLabels[]={TEXT("COM / NAV"),TEXT("ADF"),TEXT("TRANSPONDER")};
 const TCHAR* RadioValues[]={TEXT("118.700     110.30"),TEXT("375.0"),TEXT("1200")};
 for(int I=0;I<3;++I){const FVector2D O(1160,478+I*57);Rect(O,FVector2D(330,48),RadioCase);Rect(O+FVector2D(30,8),FVector2D(267,23),FLinearColor(.019f,.016f,.009f));Text(RadioValues[I],O+FVector2D(166,19),.88f,Orange);Text(RadioLabels[I],O+FVector2D(159,39),.37f,Gray);}
 // Reference engine instruments are grouped left; live values remain 170B values.
 const FVector2D RP=FlightlineCockpitLayout::RPM,FU=FlightlineCockpitLayout::Fuel,FL=FlightlineCockpitLayout::Flaps,TR=FlightlineCockpitLayout::Trim;
 for(auto O:{RP,FU,FL,TR}){BeginGauge(O);Face(O,46);EndGauge();}
 auto SmallScale=[&](FVector2D O,int Count,float Max){for(int J=0;J<=Count*4;++J){float A=-135+270*J/(Count*4.f);Line(Point(O,J%4==0?32:37,A),Point(O,41,A),White,J%4==0?1.1f:.6f);if(J%4==0)Text(FString::Printf(TEXT("%.0f"),Max*J/(Count*4.f)),Point(O,25,A),.57f);}};
 BeginGauge(RP);SmallScale(RP,6,30);Text(TEXT("RPM"),RP+FVector2D(0,12),.6f);Text(TEXT("HUNDREDS"),RP+FVector2D(0,22),.4f);Arc(RP,43,-135+270*1800/3000.f,-135+270*2450/3000.f,FLinearColor(.2f,.4f,.15f),2);Hand(RP,GaugeNeedleAngle(5,Values[3]),32);EndGauge();
 BeginGauge(FU);SmallScale(FU,4,42);Text(TEXT("FUEL"),FU+FVector2D(0,12),.6f);Text(TEXT("TOTAL GAL"),FU+FVector2D(0,22),.4f);Hand(FU,GaugeNeedleAngle(6,Values[4]),32);EndGauge();
 BeginGauge(FL);SmallScale(FL,4,40);Text(TEXT("FLAPS"),FL+FVector2D(0,12),.55f);Text(TEXT("DEGREES"),FL+FVector2D(0,22),.4f);Hand(FL,GaugeNeedleAngle(7,Values[5]),32);EndGauge();
 BeginGauge(TR);
 for(int J=0;J<=8;++J){float A=-135+J*33.75f;Line(Point(TR,J%2==0?33:37,A),Point(TR,41,A),White);}
 Text(TEXT("TRIM"),TR+FVector2D(0,15),.55f);Text(TEXT("DN"),Point(TR,27,-135),.45f);Text(TEXT("UP"),Point(TR,27,135),.45f);Hand(TR,GaugeNeedleAngle(8,Values[6]),32);EndGauge();
 const FVector2D Clock=FlightlineCockpitLayout::Clock;BeginGauge(Clock);Face(Clock,40);
 Text(TEXT("FLIGHT TIME"),Clock+FVector2D(0,-19),.42f,Gray);Rect(Clock+FVector2D(-30,-6),FVector2D(60,17),FLinearColor(.018f,.026f,.024f));
 const int32 Seconds=FMath::Max(0,FMath::FloorToInt(SimTime));Text(FString::Printf(TEXT("%02d:%02d"),(Seconds/60)%100,Seconds%60),Clock+FVector2D(0,2),.72f,FLinearColor(.44f,.55f,.45f));Text(TEXT("ELAPSED"),Clock+FVector2D(0,23),.37f,Gray);EndGauge();
 const FVector2D Electric=FlightlineCockpitLayout::Electrical;BeginGauge(Electric);Face(Electric,46);Text(TEXT("ELECTRICAL"),Electric+FVector2D(0,-20),.42f,Gray);Text(TEXT("OFF"),Electric+FVector2D(0,0),.85f,Orange);Text(TEXT("BUS"),Electric+FVector2D(0,22),.43f,Gray);EndGauge();
 // Compact lower placards and switch legends leave the copilot panel uncluttered.
 // Canvas text alone does not supply a reliable alpha mask; backed placards
 // keep legends visible through the masked live-face material.
 Rect(FVector2D(252,730),FVector2D(700,135),Ink);
 Rect(FVector2D(1056,786),FVector2D(320,77),Ink);
 Rect(FVector2D(335,683),FVector2D(370,44),Ink);
 Rect(FVector2D(476,206),FVector2D(148,25),Ink);
 Rect(FVector2D(1618,235),FVector2D(224,30),Ink);
 const FLinearColor Label(.69f,.70f,.66f);
 Text(TEXT("FLIGHTLINE"),FVector2D(550,219),.59f,Label);
 Text(TEXT("SMOKING PROHIBITED"),FVector2D(1730,250),.43f,Label);
 Text(TEXT("FLIGHT INSTRUMENTS"),FVector2D(640,647),.38f,Label);
 Text(TEXT("CARBURETOR HEAT - APPLY BEFORE POWER REDUCTION"),FVector2D(504,702),.31f,Label);
 Text(TEXT("CHECK FUEL QUANTITY BEFORE FLIGHT"),FVector2D(497,717),.31f,Label);
 const TCHAR* SwitchNames[]={TEXT("MASTER"),TEXT("AVIONICS"),TEXT("PITOT"),TEXT("NAV"),TEXT("BEACON"),TEXT("LANDING"),TEXT("TAXI"),TEXT("STROBE"),TEXT("CABIN")};
 for(int I=0;I<9;++I)Text(SwitchNames[I],FVector2D(300+I*78,812),.37f,Label);
 for(int I=0;I<10;++I){Text(FString::FromInt(I%3==0?10:5),FVector2D(300+I*70,745),.36f,Label);}
 Text(TEXT("CIRCUIT BREAKERS"),FVector2D(601,773),.34f,Label);
 Text(TEXT("THROTTLE"),FVector2D(1100,811),.43f,Label);Text(TEXT("CARB HEAT"),FVector2D(1198,811),.40f,Label);Text(TEXT("MIXTURE"),FVector2D(1296,811),.43f,Label);
}


