// I Can Fix Him - AI Game Jam 2026
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dialogue/FixHimDialogueSubsystem.h"
#include "Engine/GameInstance.h"
#include "Dialogue/FixHimVoiceSubsystem.h"
#include "Sound/SoundWave.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "World/FixHimFace.h"
#include "World/FixHimGesture.h"
#include "Animation/Skeleton.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFixHimFaceTest, "FixHim.Character.Wyatt",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFixHimFaceTest::RunTest(const FString& Parameters)
{
	// Read the production script without starting a game or touching a save.
	auto* Dialogue = NewObject<UFixHimDialogueSubsystem>(NewObject<UGameInstance>());
	Dialogue->ReloadDefinitions();
	const FHunkDefinition* Def = Dialogue->FindHunk(TEXT("wyatt"));
	if (!TestNotNull(TEXT("Wyatt definition"), Def)) return false;
	TestTrue(TEXT("Performance enabled"), Def->bExpressions);
	auto ObjectPath = [](const FString& Package) { return Package + TEXT(".") + FPaths::GetBaseFilename(Package); };
	USkeletalMesh* Model = LoadObject<USkeletalMesh>(nullptr, *ObjectPath(Def->Mesh));
	if (!TestNotNull(TEXT("Wyatt mesh"), Model)) return false;
	TestNotNull(TEXT("Intro portrait"), LoadObject<UTexture2D>(nullptr, *ObjectPath(Def->Portrait)));
	auto* Mesh = NewObject<USkeletalMeshComponent>();
	Mesh->SetSkeletalMesh(Model);
	UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, *ObjectPath(Def->Idle));
	if (!TestNotNull(TEXT("Dialogue idle"), Idle)) return false;
	TestTrue(TEXT("Dialogue idle shares the facial mesh skeleton"), Idle->GetSkeleton() == Model->GetSkeleton());
	UAnimSequence* Push = LoadObject<UAnimSequence>(nullptr, *ObjectPath(Def->PushGlasses));
	if (!TestNotNull(TEXT("Glasses push clip"), Push)) return false;
	TestTrue(TEXT("Gesture shared skeleton"), Push->GetSkeleton() == Model->GetSkeleton());
	TestNotNull(TEXT("Sliding glasses"), Model->FindMorphTarget(TEXT("GlassesSlip")));
	TestNotNull(TEXT("Curl tips"), Model->FindMorphTarget(TEXT("StaticFrizz")));
	TestNotNull(TEXT("Root arc"), Model->FindMorphTarget(TEXT("StaticRootArc")));
	TestNotNull(TEXT("Tip arc"), Model->FindMorphTarget(TEXT("StaticTipArc")));
	TestNotNull(TEXT("Combined bend"), Model->FindMorphTarget(TEXT("StaticCoupling")));
	TestNotNull(TEXT("Static hair"), Model->FindMorphTarget(TEXT("StaticLift")));
	const FDialogueNode* Flirt = Def->FindNode(TEXT("v1_flirt"));
	if (!TestTrue(TEXT("Flirt narration exists"), Flirt && !Flirt->Lines.IsEmpty())) return false;
	const FDialogueLine& Narration = Flirt->Lines[0];
	TestTrue(TEXT("Parsed gesture"), Narration.Gesture == TEXT("PushGlasses"));
	TestFalse(TEXT("No tag in subtitles"), Narration.Text.Contains(TEXT("{gesture:")));
	TestFalse(TEXT("No duplicate zap at line start"), Narration.Sfx.Contains(TEXT("Zap")));

	// Compare the animated index pad with the head-relative bridge, including the slide.
	const FReferenceSkeleton& Bones = Push->GetSkeleton()->GetReferenceSkeleton();
	auto Point = [&](UAnimSequence* Sequence, FName Bone, FVector ReferencePoint, double Frame)
	{
		const FTransform Rest(Model->GetComposedRefPoseMatrix(Mesh->GetBoneIndex(Bone)));
		FVector P = Rest.InverseTransformPosition(ReferencePoint);
		for (int32 I = Bones.FindBoneIndex(Bone); I != INDEX_NONE; I = Bones.GetParentIndex(I))
		{
			FTransform Local;
			Sequence->GetBoneTransform(Local, FSkeletonPoseBoneIndex(I), FAnimExtractContext(Frame / 30.), false);
			P = Local.TransformPosition(P);
		}
		return P;
	};
	double Worst = 0.;
	for (int32 Frame = 55; Frame <= 69; ++Frame)
	{
		const FVector Bridge = FGlassesGesture::Bridge, Pivot(0., -2.4, 163.5);
		const FVector Slipped = Pivot + FQuat(FVector::ForwardVector, -.115).RotateVector(Bridge - Pivot) + FVector(0., .88, 0.);
		const FVector Target = FMath::Lerp(Slipped, Bridge, FMath::SmoothStep(57., 69., double(Frame)));
		const FVector Pad = Point(Push, TEXT("index_03_r"), FGlassesGesture::Pad, Frame);
		Worst = FMath::Max(Worst, FVector::Distance(Pad, Point(Push, TEXT("head"), Target, Frame)));
	}
	AddInfo(FString::Printf(TEXT("Max pad anchor to bridge distance %.3f cm"), Worst));
	TestTrue(TEXT("Index pad stays at the bridge"), Worst < .2);

	const double Gap = FVector::Distance(Point(Push, TEXT("head"), FGlassesGesture::Bridge, 72),
		Point(Push, TEXT("index_03_r"), FGlassesGesture::Pad, 72));
	TestTrue(TEXT("Small spark gap at blink"), Gap > .8 && Gap < 2.4);

	FDialogueView Cue;
	Cue.NodeId = Flirt->Id;
	Cue.Gesture = Narration.Gesture;
	FGlassesGesture Body;
	Body.Show(Cue);
	TestFalse(TEXT("No premature spark"), Body.Advance(1.9f));
	Body.Show(Cue);
	TestEqual(TEXT("No restart on rebroadcast"), Body.Frame, 57.f, .001f);
	TestTrue(TEXT("Spark once even on a long frame"), Body.Advance(.44f));
	TestFalse(TEXT("Spark cannot repeat"), Body.Advance(.1f));
	Body.Advance(4.f);
	TestEqual(TEXT("Fully back to idle"), Body.Weight, 0.f);
	Body = {};
	Body.Show(Cue);
	Body.Advance(2.f);
	FDialogueView NextLine = Cue;
	NextLine.LineIndex++;
	NextLine.Gesture = NAME_None;
	Body.Show(NextLine);
	TestFalse(TEXT("Cancelled contact"), Body.Advance(.19f));
	TestTrue(TEXT("Skip eases out"), Body.Weight > 0.f && Body.Weight < 1.f);
	TestFalse(TEXT("Skip suppresses spark"), Body.Advance(.5f));
	TestEqual(TEXT("No stuck arm"), Body.Weight, 0.f);
	Cue.bIsReturn = true;
	Body.Show(Cue);
	TestFalse(TEXT("Return suppresses gesture"), Body.Advance(2.4f));

	FFixHimFace Face;
	if (!TestTrue(TEXT("Cue and morph bindings"), Face.Load(*Def, *Mesh))) return false;
	if (!TestTrue(TEXT("Trim slot present"), Face.TrimSlot != INDEX_NONE)) return false;
	auto* Trim = Mesh->CreateDynamicMaterialInstance(Face.TrimSlot);
	if (!TestNotNull(TEXT("Trim material"), Trim)) return false;
	auto ToothLight = [&]() { return Trim->K2_GetScalarParameterValue(TEXT("ToothLight")); };
	Face.UpdateTeeth(*Mesh, Face.Poses.FindChecked(TEXT("Full Smile")));
	TestEqual(TEXT("Full smile retains enamel brightness"), ToothLight(), 1.f, .001f);
	Face.UpdateTeeth(*Mesh, Face.Poses.FindChecked(TEXT("Flirty")));
	TestTrue(TEXT("Narrow smile shadows the teeth"), ToothLight() > .14f && ToothLight() < .3f);
	Face.Stop(*Mesh);
	TestEqual(TEXT("Stop resets tooth lighting"), ToothLight(), .14f, .001f);
	auto Present = [&](const TCHAR* Node, int32 Line, float Seconds, bool bReturn = false)
	{
		FDialogueView View;
		View.HunkId = Def->Id;
		View.NodeId = Node;
		View.LineIndex = Line;
		View.bIsReturn = bReturn;
		Face.Show(View);
		Face.Tick(*Mesh, Seconds);
	};
	auto Weight = [&](FName Name) { return Mesh->GetMorphTarget(Name); };
	auto Check = [&](FName Name, float Expected)
	{
		TestEqual(*Name.ToString(), Weight(Name), Expected, .0001f);
	};

	// Match every spoken line to its imported sound and the timing baked for that take.
	int32 Spoken = 0;
	for (const auto& Pair : Def->Nodes)
	{
		const FDialogueNode& Node = Pair.Value;
		for (int32 Index = 0; Index < Node.Lines.Num(); ++Index)
		{
			if (Node.Lines[Index].Speaker != EDialogueSpeaker::Hunk) continue;
			const FString Key = UFixHimVoiceSubsystem::MakeKey(Def->Id, Node.Id, Index);
			const auto* Clip = Face.Speech.Find(Key);
			if (!TestNotNull(*Key, Clip)) continue;
			const FString Path = TEXT("/Game/ICanFixHim/Audio/VO/wyatt/") + Key;
			const auto* Wave = LoadObject<USoundWave>(nullptr, *ObjectPath(Path));
			if (TestNotNull(*Path, Wave))
			{
				TestEqual(*Key, Wave->Duration, Clip->Seconds, .001f);
				TestTrue(*FString::Printf(TEXT("%s uses inline playback for lip sync"), *Key),
					Wave->GetLoadingBehavior() == ESoundWaveLoadingBehavior::ForceInline);
			}
			++Spoken;
		}
	}
	TestEqual(TEXT("All spoken lines have matching animation"), Spoken, 229);
	TestEqual(TEXT("No orphan animation tracks"), Face.Speech.Num(), Spoken);
	for (const TCHAR* Node : { TEXT("w_rs_home"), TEXT("w_rs_moved"), TEXT("fh_wyatt"), TEXT("fw_rs") })
	{
		const FString Key = UFixHimVoiceSubsystem::MakeKey(TEXT("epilogue"), Node, 1);
		const FString Path = TEXT("/Game/ICanFixHim/Audio/VO/epilogue/") + Key;
		TestNotNull(*Key, LoadObject<USoundWave>(nullptr, *ObjectPath(Path)));
	}

	auto Sample = [&](float Time) { Face.Tick(*Mesh, 1.f / 60.f, {}, nullptr, Time); };
	Present(TEXT("v1_flirt"), 1, 0.f);
	Sample(.6f);
	TestTrue(TEXT("K leaves the teeth in partial shade"), ToothLight() > .35f && ToothLight() < .55f);
	Sample(1.6f); // "Me?" keeps the surprised eyes but seals the M.
	TestEqual(TEXT("M closes the mouth"), ToothLight(), .14f, .001f);
	Check(TEXT("eyeWideLeft"), 1.f);
	Check(TEXT("jawOpen"), 0.f);
	TestTrue(TEXT("Lips together on M"), Weight(TEXT("mouthPress")) > .65f);
	Sample(2.6f);
	TestTrue(TEXT("Open Oh admits more light"), ToothLight() > .85f);
	TestTrue(TEXT("Rounded Oh"), Weight(TEXT("mouthFunnel")) > .6f);
	Check(TEXT("eyeWideLeft"), 0.f);
	Present(TEXT("v1_flirt"), 1, .32f, true);
	Sample(2.6f);
	Check(TEXT("mouthFunnel"), 0.f);
	Check(TEXT("mouthSmileRight"), .98f);
	Present(TEXT("v4_love"), 2, 0.f);
	Sample(1.5f); // The first love hangs in the air.
	Check(TEXT("jawOpen"), 0.f);
	Check(TEXT("mouthSmileLeft"), .69f * .78f);
	Sample(2.6f);
	Check(TEXT("browInnerUpLeft"), 1.f);
	TestTrue(TEXT("Nervous half-smile on the apology"), Weight(TEXT("mouthSmileLeft")) < .25f);
	Sample(4.6f);
	Check(TEXT("browDownLeft"), .65f);
	Sample(7.8f);
	Check(TEXT("browInnerUpLeft"), .4f);
	TestTrue(TEXT("Final V"), Weight(TEXT("mouthF")) > .6f);
	Face.Tick(*Mesh, .1f);
	Check(TEXT("mouthF"), 0.f);
	Check(TEXT("mouthSmileLeft"), .63f);
	Face.Stop(*Mesh);
	Check(TEXT("mouthSmileLeft"), 0.f);

	const int32 Flyaways = Mesh->GetMaterialIndex(FGlassesGesture::FlyawaySlot);
	const int32 Hair = Mesh->GetMaterialIndex(TEXT("Wyatt_Hair"));
	if (!TestTrue(TEXT("Static section and hair exist"), Hair != INDEX_NONE && Flyaways != INDEX_NONE)) return false;
	auto* Hidden = Mesh->GetMaterial(Flyaways);
	TestTrue(TEXT("Fine hair hidden by default"), Hidden && Hidden != Mesh->GetMaterial(Hair));
	// Same copper bridge after the repair, but the missing shock is the point.
	UAnimSequence* Quiet = LoadObject<UAnimSequence>(nullptr, *ObjectPath(Def->QuietPush));
	const FDialogueNode* Calm = Def->FindNode(TEXT("v4_calm"));
	if (!TestTrue(TEXT("Quiet push binding"), Quiet && Quiet->GetSkeleton() == Model->GetSkeleton()
		&& Calm && Calm->Lines.Num() == 3)) return false;
	const FDialogueLine& Wait = Calm->Lines[1];
	TestTrue(TEXT("Only the quiet cue"), Wait.Gesture == TEXT("QuietPush") && !Wait.Sfx.Contains(TEXT("Zap"))
		&& !Wait.Text.Contains(TEXT("{gesture:")));
	FDialogueView Inspect;
	Inspect.NodeId = Calm->Id;
	Inspect.LineIndex = 1;
	Inspect.Speaker = Wait.Speaker;
	Inspect.Gesture = Wait.Gesture;
	FGlassesGesture Still;
	Still.Show(Inspect);
	Face.Show(Inspect);
	double QuietGap = 0.;
	bool bQuietSpark = false;
	for (int32 Frame = 1; Frame <= 112; ++Frame)
	{
		bQuietSpark |= Still.Advance(1.f / 30.f);
		Still.ApplyCurlPose(*Mesh);
		Face.Tick(*Mesh, 1.f / 30.f, {}, &Still);
		if (Frame >= 30 && Frame <= 51)
		{
			const FVector Pivot(0., -2.4, 163.5), Bridge = FGlassesGesture::Bridge;
			const FVector Low = Pivot + FQuat(FVector::ForwardVector, -.115).RotateVector(Bridge - Pivot) + FVector(0., .88, 0.);
			const FVector Wrap = Point(Quiet, TEXT("head"), FMath::Lerp(Bridge, Low, double(Still.Slip())), Frame);
			QuietGap = FMath::Max(QuietGap, FVector::Distance(Wrap, Point(Quiet, TEXT("index_03_r"), FGlassesGesture::Pad, Frame)));
		}
		if (Frame == 72)
		{
			const FVector Pad = Point(Quiet, TEXT("index_03_r"), FGlassesGesture::Pad, Frame);
			const FVector Relative = Pad - Point(Quiet, TEXT("head"), Face.EyeCenter, Frame);
			TestTrue(TEXT("Inspection beside the face"), Relative.X < -6. && Relative.Y > 18. && Relative.Z < -3.);
			TestTrue(TEXT("No shock blink or gasp"), Weight(TEXT("eyeBlinkLeft")) < .3f && Weight(TEXT("jawOpen")) < .2f);
		}
		Check(TEXT("StaticLift"), 0.f);
		Check(TEXT("StaticFrizz"), 0.f);
		TestTrue(TEXT("No charged material"), Mesh->GetMaterial(Flyaways) == Hidden);
	}
	AddInfo(FString::Printf(TEXT("Quiet pad anchor to bridge distance %.3f cm"), QuietGap));
	TestTrue(TEXT("Finger waits against the bridge"), QuietGap < .2);
	TestFalse(TEXT("No quiet zap"), bQuietSpark);
	TestEqual(TEXT("Quiet recovery"), Still.Weight, 0.f);
	Face.Stop(*Mesh);
	FDialogueView Hands = Inspect;
	Hands.LineIndex++;
	Hands.Gesture = NAME_None;
	Hands.Speaker = Calm->Lines[2].Speaker;
	Still = {};
	Still.Show(Inspect);
	Still.Advance(.72f);
	Still.Show(Hands);
	TestFalse(TEXT("Skipping the approach cancels contact"), Still.bPlaying);
	Still.Advance(.5f);
	TestEqual(TEXT("No leftover slide"), Still.Slip(), 0.f);
	Still.Show(Inspect);
	Still.Advance(1.8f);
	Still.Show(Hands);
	TestTrue(TEXT("Inspection finishes under speech"), Still.bPlaying);
	TestFalse(TEXT("Cross frame 69 without a spark"), Still.Advance(.7f));
	Still.Show(NextLine);
	TestFalse(TEXT("Leaving the scene releases the arm"), Still.bPlaying);
	Inspect.bIsReturn = true;
	Still.Show(Inspect);
	TestFalse(TEXT("No quiet replay on return"), Still.bPlaying);

	FGlassesGesture Curls;
	Cue.bIsReturn = false;
	Curls.Show(Cue);
	for (int32 Frame = 1; Frame <= 106; ++Frame)
	{
		Curls.Advance(1.f / 30.f);
		Curls.ApplyCurlPose(*Mesh);
		if (Frame >= 11 && Frame <= 69)
		{
			Check(TEXT("StaticLift"), .84f);
			Check(TEXT("StaticFrizz"), .82f);
			Check(TEXT("StaticCoupling"), .9712f);
			TestTrue(TEXT("Charged through contact"), Mesh->GetMaterial(Flyaways) == Mesh->GetMaterial(Hair));
		}
		if (Frame == 75) Check(TEXT("StaticCoupling"), 1.f);
	}
	Check(TEXT("StaticLift"), 0.f);
	Check(TEXT("StaticFrizz"), 0.f);
	TestTrue(TEXT("Hidden after discharge"), Mesh->GetMaterial(Flyaways) == Hidden);

	// Interrupt the peak. The midpoint correctives must still work during release.
	Curls = {};
	Curls.Show(Cue);
	Curls.Advance(2.5f);
	Curls.ApplyCurlPose(*Mesh);
	Check(TEXT("StaticCoupling"), 1.f);
	Check(TEXT("StaticRootArc"), 0.f);
	Curls.Show(NextLine);
	Curls.Advance(.21f);
	Curls.ApplyCurlPose(*Mesh);
	Check(TEXT("StaticRootArc"), 1.f);
	Check(TEXT("StaticTipArc"), 1.f);
	Check(TEXT("StaticCoupling"), .75f);
	Curls.Advance(.3f);
	Curls.ApplyCurlPose(*Mesh);
	TestTrue(TEXT("No flyaways after skip"), Mesh->GetMaterial(Flyaways) == Hidden);
	for (const TCHAR* Key : {TEXT("StaticLift"), TEXT("StaticFrizz"), TEXT("StaticRootArc"), TEXT("StaticTipArc"), TEXT("StaticCoupling")})
		Check(Key, 0.f);

	Present(TEXT("v1"), 4, .32f);
	Check(TEXT("Lid_arc_R"), .7884f);
	Check(TEXT("Gaze_Vertical"), -.139173f);
	Check(TEXT("Lid_follow_L"), .1632864f);
	Check(TEXT("Blink_compensation_eyeSquintRight"), .037368f);
	Present(TEXT("v1_aside_wrong"), 3, .32f);
	Check(TEXT("mouthSmileTeeth"), 1.f);
	Check(TEXT("jawOpen"), 0.f);
	Check(TEXT("Gaze_Vertical"), 0.f);
	Present(TEXT("v1"), 4, .32f, true);
	Check(TEXT("mouthSmileTeeth"), 0.f);
	Check(TEXT("eyeBlinkLeft"), .27f);

	// A skip must blend out of the intermediate controls and recompute the eyelid arc.
	Present(TEXT("v1_flirt"), 1, .16f);
	const float Mid = (.27f + .16f) * .5f;
	Check(TEXT("Lid_arc_R"), 4.f * Mid * (1.f - Mid));
	Present(TEXT("v1"), 2, 0.f);
	Check(TEXT("eyeBlinkRight"), Mid);
	Present(TEXT("v1"), 2, .32f);
	Check(TEXT("jawOpen"), .195f);
	Check(TEXT("mouthSmileTeeth"), 0.f);
	Face.Stop(*Mesh);
	Check(TEXT("jawOpen"), 0.f);

	Present(TEXT("v4_more"), 1, .2f);
	Check(TEXT("eyeBlinkRight"), 1.f);
	Present(TEXT("v4_more"), 1, .27f);
	Face.Tick(*Mesh, .31f);
	Check(TEXT("eyeBlinkRight"), .16f);
	Present(TEXT("v4_more"), 1, .2f, true);
	Check(TEXT("eyeBlinkRight"), .16f);
	Present(TEXT("unknown"), 0, .32f);
	Check(TEXT("mouthSmileLeft"), 0.f);
	Mesh->SetMorphTarget(TEXT("Fringe_sway"), .4f);
	Face.Stop(*Mesh);
	Check(TEXT("Fringe_sway"), .4f);
	// Place synthetic lenses relative to the head so the checks are independent of world placement.
	const int32 Head = Mesh->GetBoneIndex(TEXT("head"));
	const FTransform Reference(Model->GetComposedRefPoseMatrix(Head));
	auto Lens = [&](const FVector& Direction)
	{
		const FVector Point = FVector(0., 5.139, 163.102) + Direction;
		return Mesh->GetBoneTransform(Head).TransformPosition(Reference.InverseTransformPosition(Point));
	};
	const FVector Front = Lens(FVector(0., 200., 0.));
	Present(TEXT("v1"), 4, .32f);
	Face.Tick(*Mesh, .7f, Front);
	Check(TEXT("Gaze_Horizontal"), 0.f);
	Check(TEXT("Gaze_Vertical"), 0.f);
	Check(TEXT("Lid_follow_L"), 0.f);
	Check(TEXT("mouthSmileLeft"), .69f);
	// A held face must keep tracking. Beyond the tested travel the eyeballs stay inside their lids.
	Face.Tick(*Mesh, .01f, Lens(FVector(100., 200., 100.)));
	Check(TEXT("Gaze_Horizontal"), .207912f);
	Check(TEXT("Gaze_Vertical"), .139173f);
	Face.Tick(*Mesh, .01f, Lens(FVector(-20., 200., 0.)));
	Check(TEXT("Gaze_Horizontal"), -.099504f);
	Check(TEXT("Gaze_Vertical"), 0.f);
	Present(TEXT("v1"), 4, 0.f, true);
	Face.Tick(*Mesh, .32f, Front);
	Check(TEXT("Gaze_Horizontal"), 0.f);
	Check(TEXT("Gaze_Vertical"), 0.f);
	Face.Stop(*Mesh);

	Cue.bIsReturn = false;
	Body = {};
	Body.Show(Cue);
	Face.Show(Cue);
	for (int32 Frame = 1; Frame <= 175; ++Frame)
	{
		Body.Advance(1.f / 30.f);
		Face.Tick(*Mesh, 1.f / 30.f, Front, &Body);
		if (Frame == 61)
		{
			Check(TEXT("eyeBlinkRight"), .1161f);
			Check(TEXT("mouthSmileLeft"), .69f);
			Check(TEXT("jawOpen"), 0.f);
			Check(TEXT("Gaze_Vertical"), 0.f);
		}
		if (Frame == 72) Check(TEXT("eyeBlinkLeft"), 1.f);
		if (Frame == 73) Check(TEXT("jawOpen"), .36f);
	}
	Check(TEXT("mouthSmileLeft"), .69f);
	Check(TEXT("Gaze_Vertical"), 0.f);
	Face.Stop(*Mesh);
	return true;
}
#endif
