// I Can Fix Him - AI Game Jam 2026
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dialogue/FixHimDialogueSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "World/FixHimFace.h"
#include "World/FixHimGesture.h"
#include "World/FixHimPuffFx.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFixHimEncounterTest, "FixHim.Character.WyattEncounters",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFixHimEncounterTest::RunTest(const FString& Parameters)
{
	auto* Dialogue = NewObject<UFixHimDialogueSubsystem>(NewObject<UGameInstance>());
	Dialogue->ReloadDefinitions();
	const FHunkDefinition* Def = Dialogue->FindHunk(TEXT("wyatt"));
	if (!TestNotNull(TEXT("Wyatt"), Def)) return false;
	auto Path = [](const FString& Asset) { return Asset + TEXT(".") + FPaths::GetBaseFilename(Asset); };
	auto* Model = LoadObject<USkeletalMesh>(nullptr, *Path(Def->Mesh));
	if (!TestNotNull(TEXT("Skeletal mesh"), Model)) return false;
	auto* Mesh = NewObject<USkeletalMeshComponent>();
	Mesh->SetSkeletalMesh(Model);
	const auto* Fire = LoadObject<UMaterialInterface>(nullptr, *Path(Def->SleeveFire));
	TestNotNull(TEXT("Cuff effect"), Fire);
	const auto* Arc = LoadObject<UMaterialInterface>(nullptr, *Path(Def->SparkArc));
	const auto* Trail = LoadObject<UMaterialInterface>(nullptr, *Path(Def->SparkTrail));
	auto CheckControl = [&](const UMaterialInterface* Material, const TCHAR* Control)
	{
		float Value = -1.f;
		TestTrue(FString::Printf(TEXT("Material input %s"), Control),
			Material && Material->GetScalarParameterValue(FMaterialParameterInfo(Control), Value));
	};
	for (const auto* Control : {TEXT("Span"), TEXT("Contact"), TEXT("Power"), TEXT("Fixture")})
		CheckControl(Arc, Control);
	CheckControl(Trail, TEXT("Warmth"));
	for (const auto* Control : {TEXT("Frame"), TEXT("Heat"), TEXT("Presence")})
		CheckControl(Fire, Control);
	auto Sequence = [&](const FString& Asset, float End)
	{
		auto* Clip = LoadObject<UAnimSequence>(nullptr, *Path(Asset));
		if (TestNotNull(*Asset, Clip))
		{
			TestTrue(TEXT("Shared skeleton"), Clip->GetSkeleton() == Model->GetSkeleton());
			TestTrue(TEXT("30 Hz clock"), FMath::IsNearlyEqual(30.f * Clip->GetPlayLength(), End, .001f));
		}
		return Clip;
	};
	auto* Arrive = Sequence(Def->Arrive, 63.f);
	auto* Depart = Sequence(Def->Depart, 63.f);
	auto* Sleeve = Sequence(Def->Sleeve, 92.f);
	if (!Sequence(Def->Farewell, 63.f) || !Arrive || !Depart || !Sleeve) return false;

	// Check the actual imported keys, including animation compression.
	const auto& Bones = Model->GetSkeleton()->GetReferenceSkeleton();
	auto Point = [&](UAnimSequence* Clip, double Frame, FName Bone, FVector Reference, const FDialogueActing* Acting = nullptr)
	{
		const FTransform Bind(Model->GetComposedRefPoseMatrix(Mesh->GetBoneIndex(Bone)));
		FVector P = Bind.InverseTransformPosition(Reference);
		for (int32 I = Bones.FindBoneIndex(Bone); I != INDEX_NONE; I = Bones.GetParentIndex(I))
		{
			FTransform Local;
			Clip->GetBoneTransform(Local, FSkeletonPoseBoneIndex(I), FAnimExtractContext(double(Frame) / 30.), false);
			if (Acting)
			{
				const int32 Index = Mesh->GetBoneIndex(Bones.GetBoneName(I));
				if (const auto* Joint = Acting->Snapshot().FindByPredicate([Index](const auto& J) { return J.MeshIndex == Index; }))
					Local.SetRotation(Joint->Apply(Local.GetRotation()));
			}
			P = Local.TransformPosition(P);
		}
		return P;
	};
	const FName Lead = TEXT("foot_l");
	const FVector Foot = Model->GetComposedRefPoseMatrix(Mesh->GetBoneIndex(Lead)).GetOrigin();
	const FVector Mark = Point(Arrive, 63, Lead, Foot);
	double Slide = 0.;
	for (int32 Frame = 21; Frame <= 63; ++Frame)
		Slide = FMath::Max(Slide, FVector::Distance(Mark, Point(Arrive, Frame, Lead, Foot)));
	TestTrue(TEXT("No sliding after touchdown"), Slide < .25);
	TestTrue(TEXT("Departure leaves the floor"), Point(Depart, 55, Lead, Foot).Z > Mark.Z + 40.);
	// Vertex 25 on the ring finger and its two measured contacts on the cuff.
	auto Gap = [&](int32 Frame, FVector Cuff)
	{
		return FVector::Distance(Point(Sleeve, Frame, TEXT("upperarm_l"), Cuff),
			Point(Sleeve, Frame, TEXT("ring_03_r"), FVector(-45.07, 1.01, 77.82)));
	};
	const double Pat = Gap(37, FVector(26.59, 3.09, 125.97));
	const double Press = Gap(50, FVector(27.59, 2.77, 126.06));
	AddInfo(FString::Printf(TEXT("Lead boot drift %.3f cm. Cuff contacts %.3f and %.3f cm."), Slide, Pat, Press));
	TestTrue(TEXT("Two distinct sleeve contacts"), Pat < .4 && Press < .4 &&
		Gap(45, FVector(25., 4.5, 126.)) > 20.);

	// In component space +Y is forward. Keep the far eye in view at
	// discovery, then let him meet the player before the arms settle.
	auto FaceDirection = [&](int32 Frame)
	{
		const FVector Eye(0., 5.139, 163.102);
		const FVector Ahead = Point(Sleeve, Frame, TEXT("head"), Eye + FVector(0., 10., 0.));
		return (Ahead - Point(Sleeve, Frame, TEXT("head"), Eye)).GetSafeNormal();
	};
	const FVector Discovery = FaceDirection(21);
	TestTrue(TEXT("Three-quarter look at the flame"), Discovery.X > .20 && Discovery.Y > .88 && Discovery.Z > -.22);
	const FVector LookBack = FaceDirection(80);
	TestTrue(TEXT("Chin lifts on the look back"), LookBack.Y > .96 && FMath::Abs(LookBack.Z) < .07);

	FDialogueView View;
	View.HunkId = Def->Id;
	auto Show = [&](const TCHAR* Node, int32 Line)
	{
		View.NodeId = Node;
		View.LineIndex = Line;
		const auto& Spoken = Def->FindNode(Node)->Lines[Line];
		View.Gesture = Spoken.Gesture;
		View.Speaker = Spoken.Speaker;
		View.bIsReturn = false;
	};
	Show(TEXT("v1"), 0);
	TestTrue(TEXT("The sleeve follows the intro card"), View.Gesture == TEXT("Sleeve"));
	Show(TEXT("v1_end"), 5);
	TestTrue(TEXT("First departure precedes the final word"), View.Gesture == TEXT("Fold"));
	Show(TEXT("v1_end"), 6);
	TestTrue(TEXT("No second goodbye"), View.Gesture.IsNone() && View.Speaker == EDialogueSpeaker::Hunk);
	Show(TEXT("v4_rs2"), 1);
	TestTrue(TEXT("No early departure when he stays"), View.Gesture.IsNone());
	for (const TCHAR* Node : {TEXT("v4_rf_no"), TEXT("v4_rf_go"), TEXT("v4_call_grumpy"), TEXT("v4_call_kind"), TEXT("v4_fs")})
	{
		Show(Node, Def->FindNode(Node)->Lines.Num() - 1);
		TestTrue(TEXT("Quiet goodbye during the final narration"), View.Gesture == TEXT("Farewell"));
	}

	using EClip = FEncounterGesture::EClip;
	FEncounterGesture Motion;
	Motion.Start(EClip::Arrive, FEncounterGesture::Lead);
	TestEqual(TEXT("Pre-roll poses the body before the reveal"), Motion.Weight(), 1.f);
	Motion.Advance(FEncounterGesture::ArrivalTime);
	TestTrue(TEXT("The intro finds the body at rest"), FMath::IsNearlyZero(Motion.Weight()));
	Motion.Start(EClip::Sleeve);
	Motion.Advance(37.f / 30.f);
	TestEqual(TEXT("Firm contact through the pat"), Motion.Weight(), 1.f);
	Motion.Release = FEncounterGesture::Fade;
	Motion.Advance(.25f);
	TestTrue(TEXT("An interruption eases back to the new dialogue pose"), FMath::IsNearlyEqual(Motion.Weight(), .5f));
	Motion.Advance(.25f);
	TestTrue(TEXT("No delayed press after interruption"), Motion.Clip == EClip::None && Motion.Weight() == 0.f);
	Motion.Start(EClip::Farewell, 45.f);
	Motion.Advance(1.5f);
	TestTrue(TEXT("The farewell waits for the kiss"), Motion.Leaving() && Motion.Weight() == 0.f);
	Motion.Advance(.6f);
	TestEqual(TEXT("Full pose after drawing back"), Motion.Weight(), 1.f);

	// Track the live material while changing expressions, advancing early and returning from an aside.
	FFixHimFace Face;
	if (!TestTrue(TEXT("Face"), Face.Load(*Def, *Mesh))) return false;
	const int32 FaceSlot = Mesh->GetMaterialIndex(TEXT("Wyatt_Face"));
	if (!TestTrue(TEXT("Face material"), FaceSlot != INDEX_NONE)) return false;
	auto* Skin = Mesh->CreateDynamicMaterialInstance(FaceSlot);
	if (!TestNotNull(TEXT("Live skin"), Skin)) return false;
	auto Tint = [&]() { return Skin->K2_GetScalarParameterValue(TEXT("Blush")); };
	Motion.Start(EClip::Arrive, FEncounterGesture::Lead);
	Face.BeginArrival(*Mesh, Motion);
	const auto Opening = Mesh->GetMorphTargetCurves();
	TestFalse(TEXT("Opening pose exists before creating the render proxy"), Opening.IsEmpty());
	Motion.Advance((FEncounterGesture::Lead + 2.f) / 30.f);
	Face.Tick(*Mesh, 1.f / 30.f, {}, nullptr, {}, &Motion);
	TestTrue(TEXT("First visible frame holds the opening expression"), Mesh->GetMorphTargetCurves().OrderIndependentCompareEqual(Opening));
	Face.Stop(*Mesh);
	TestTrue(TEXT("Opening controls reset on hide"), Mesh->GetMorphTargetCurves().IsEmpty());

	auto* Enamel = Mesh->CreateDynamicMaterialInstance(Mesh->GetMaterialIndex(TEXT("Wyatt_Trim")));
	if (!TestNotNull(TEXT("Live trim"), Enamel)) return false;
	// Check the rendered morph curves across both narration cards. A held
	// look back must survive the end of the sleeve's skeletal blend.
	auto Weight = [&](FName Name) { return Mesh->GetMorphTarget(Name); };
	auto CheckSleeve = [&](int32 Rate, bool bAdvance)
	{
		Show(TEXT("v1"), 0);
		Face.Show(View);
		Motion.Start(EClip::Sleeve);
		bool bGasp = true, bPress = true, bSmile = true;
		const float Dt = 1.f / Rate;
		for (int32 I = 1; I <= 3.6f * Rate; ++I)
		{
			const float Frame = I * Dt * 30.f;
			if (bAdvance && I == Rate)
			{
				Show(TEXT("v1"), 1);
				Face.Show(View);
			}
			Motion.Advance(Dt);
			Face.Tick(*Mesh, Dt, {}, nullptr, {}, &Motion);
			if (Frame >= 15.f && Frame <= 24.f)
				bGasp &= Weight(TEXT("Gaze_Horizontal")) > .07f && Weight(TEXT("Gaze_Vertical")) < -.1f &&
					Weight(TEXT("eyeWideRight")) > .95f && Weight(TEXT("eyeWideLeft")) > .95f &&
					Weight(TEXT("Lid_follow_L")) < -.1f && Weight(TEXT("Lid_follow_R")) < -.1f &&
					Weight(TEXT("jawOpen")) > .35f && Weight(TEXT("eyeBlinkRight")) < .01f &&
					Enamel->K2_GetScalarParameterValue(TEXT("ToothLight")) < .23f;
			if (Frame >= 49.f && Frame <= 52.f)
				bPress &= Weight(TEXT("eyeBlinkRight")) > .99f && Weight(TEXT("eyeBlinkLeft")) > .99f &&
					FMath::Abs(Weight(TEXT("Lid_follow_R"))) < .001f;
			if (Frame >= 81.f)
				bSmile &= Weight(TEXT("mouthSmileRight")) > Weight(TEXT("mouthSmileLeft")) + .35f &&
					Weight(TEXT("browInnerUpRight")) > .75f && Weight(TEXT("eyeBlinkLeft")) < .05f &&
					Weight(TEXT("jawOpen")) < .01f && FMath::IsNearlyZero(Weight(TEXT("Gaze_Vertical"))) &&
					FMath::IsNearlyZero(Weight(TEXT("Gaze_Horizontal"))) && Tint() > .14f;
		}
		TestTrue(FString::Printf(TEXT("Eyes widen while looking down at %d fps, card %d"), Rate, 1 + int32(bAdvance)), bGasp);
		TestTrue(FString::Printf(TEXT("Firm press closes both eyes at %d fps, card %d"), Rate, 1 + int32(bAdvance)), bPress);
		TestTrue(FString::Printf(TEXT("Closed, uneven smile outlasts the arm movement at %d fps, card %d"), Rate, 1 + int32(bAdvance)), bSmile);
		Face.Stop(*Mesh);
	};
	for (int32 Rate : {24, 30, 60, 120})
	{
		CheckSleeve(Rate, false);
		CheckSleeve(Rate, true);
	}

	// Jump to the spoken apology before either pat. At the end of the fade
	// his eyes and teeth should match the actual syllable on an ordinary read.
	auto Apology = [&](bool bSkip)
	{
		Motion = {};
		if (bSkip)
		{
			Show(TEXT("v1"), 0);
			Face.Show(View);
			Motion.Start(EClip::Sleeve);
			Motion.Advance(.6f);
			Face.Tick(*Mesh, .6f, {}, nullptr, {}, &Motion);
			Motion.Release = FEncounterGesture::Fade;
		}
		Show(TEXT("v1"), 2);
		Face.Show(View);
		for (int32 I = 1; I <= 18; ++I)
		{
			Motion.Advance(1.f / 30.f);
			Face.Tick(*Mesh, 1.f / 30.f, {}, nullptr, I / 30.f, &Motion);
		}
		TArray<float> Result{Weight(TEXT("Gaze_Horizontal")), Weight(TEXT("Lid_follow_R")),
			Weight(TEXT("jawOpen")), Weight(TEXT("mouthSmileRight")), Enamel->K2_GetScalarParameterValue(TEXT("ToothLight"))};
		Face.Stop(*Mesh);
		return Result;
	};
	const auto Clean = Apology(false);
	TestTrue(TEXT("No gasp, shadow or lip pose left after a skip"), Clean == Apology(true));

	Show(TEXT("v4_proud"), 0);
	Face.Show(View);
	float Previous = 0.f;
	for (int32 I = 0; I < 90; ++I)
	{
		Face.Tick(*Mesh, 1.f / 30.f);
		TestTrue(TEXT("Proud flush never flickers"), Tint() >= Previous && Tint() <= 1.f);
		Previous = Tint();
	}
	TestTrue(TEXT("Confession reaches full colour"), FMath::IsNearlyEqual(Tint(), 1.f));
	Show(TEXT("v1"), 3);
	Face.Show(View);
	Face.Tick(*Mesh, .36f);
	const float Fading = Tint();
	TestTrue(TEXT("A new line fades an old blush"), Fading > 0.f && Fading < 1.f);
	Face.SetBlush(.19f, .5f);
	Face.Tick(*Mesh, 0.f);
	TestTrue(TEXT("A situation starts from the current colour"), FMath::IsNearlyEqual(Tint(), Fading));
	Face.Tick(*Mesh, .6f);
	TestTrue(TEXT("Situation independent of expression"), FMath::IsNearlyEqual(Tint(), .19f));
	Face.SetBlush(2.f, 0.f);
	Face.Tick(*Mesh, 0.f);
	TestEqual(TEXT("Clip an instant blush to full strength"), Tint(), 1.f);
	Face.SetBlush(-1.f, .3f);
	Face.Tick(*Mesh, .3f);
	TestEqual(TEXT("Negative intensity clears the blush"), Tint(), 0.f);
	Show(TEXT("v1_flirt"), 1);
	View.bIsReturn = true;
	Face.Show(View);
	Face.Tick(*Mesh, .55f);
	TestTrue(TEXT("Aside restores the hold"), FMath::IsNearlyEqual(Tint(), .62f));
	Face.Stop(*Mesh);
	TestEqual(TEXT("Clean on hide"), Tint(), 0.f);

	// A late frame can reach the contact in one step. Never re-open the
	// arc if the hand rebounds past the trigger distance on the next tick.
	FFingerSpark Jump;
	TestFalse(TEXT("No sound at a distance"), Jump.Update(0.f, 9.f));
	TestEqual(TEXT("No light at a distance"), Jump.Power, 0.f);
	TestTrue(TEXT("Contact is audible even if the approach was skipped"), Jump.Update(.2f, .18f));
	TestEqual(TEXT("A direct contact has no bridge"), Jump.Span, 0.f);
	TestFalse(TEXT("No sound on rebound"), Jump.Update(.27f, 2.f));
	TestTrue(TEXT("Only the motes linger"), Jump.Span == 0.f && Jump.Power > 0.f && Jump.Power < 1.f);

	FDialogueActing Acting;
	if (!TestTrue(TEXT("Acting"), Acting.Load(*Def, *Mesh))) return false;
	auto* Idle = LoadObject<UAnimSequence>(nullptr, *Path(Def->Idle));
	if (!TestNotNull(TEXT("Idle"), Idle)) return false;
	struct FTouch { const TCHAR* Node; int32 Line; };
	const FTouch Touches[] = {
		{TEXT("v1_flirt"), 1}, {TEXT("v1_aside_dan"), 1}, {TEXT("v2"), 1},
		{TEXT("v3_cb_blackout"), 3}, {TEXT("v3_person"), 1}, {TEXT("v3_question"), 0}
	};
	for (int32 Rate : {24, 30, 60, 120})
	{
		for (const auto& Touch : Touches)
		{
			Show(Touch.Node, Touch.Line);
			Acting.Reset();
			Acting.Show(View);
			FFingerSpark Spark;
			float Age = 0.f;
			int32 Strikes = 0, Sounds = 0, Arcs = 0;
			double Closest = 100.;
			for (int32 I = 0; I < 9 * Rate; ++I)
			{
				if (Acting.Advance(1.f / Rate, {})) ++Strikes;
				if (!Strikes || Age > .5f) continue;
				Age += 1.f / Rate;
				const double F = 30. * FMath::Fmod(double(I + 1) / Rate, double(Idle->GetPlayLength()));
				const FVector A = Point(Idle, F, TEXT("index_03_l"), FFingerSpark::Left, &Acting);
				const FVector B = Point(Idle, F, TEXT("index_03_r"), FFingerSpark::Right, &Acting);
				const double Separation = FVector::Distance(A, B);
				Closest = FMath::Min(Closest, Separation);
				if (Spark.Update(Age, Separation)) ++Sounds;
				if (Spark.Power > .02f && Spark.Span > 0.f) ++Arcs;
			}
			const FString Case = FString::Printf(TEXT("%s at %d fps"), Touch.Node, Rate);
			TestEqual(TEXT("One approach on ") + Case, Strikes, 1);
			TestEqual(TEXT("One audible discharge on ") + Case, Sounds, 1);
			TestTrue(TEXT("Visible arc before contact on ") + Case, Arcs > 0);
			TestTrue(TEXT("Both pads meet on ") + Case, Closest < .15);
			TestTrue(TEXT("Dies at contact on ") + Case, Spark.Contact == 1.f && Spark.Power == 0.f);
			TestFalse(TEXT("No second strike during release"), Spark.Update(Age + .02f, 4.f));
			TestEqual(TEXT("Arc stays collapsed"), Spark.Span, 0.f);
			View.bIsReturn = true;
			Acting.Show(View);
			Acting.Advance(5.f, {});
			TestFalse(TEXT("An aside return never rearms the spark"), Acting.HasFingerContact());
		}
	}
	Show(TEXT("v1_aside_dan"), 2);
	Acting.Show(View);
	Acting.Advance(1.8f, {});
	TestFalse(TEXT("A fingertip roll on the next line is the same touch"), Acting.HasFingerContact());
	Show(TEXT("v3_question"), 0);
	Acting.Show(View);
	TestFalse(TEXT("No early discharge"), Acting.Advance(.9f, {}));
	Show(TEXT("v3_question"), 1);
	Acting.Show(View);
	TestFalse(TEXT("Advance cancels the strike"), Acting.Advance(.4f, {}));
	return true;
}
#endif
