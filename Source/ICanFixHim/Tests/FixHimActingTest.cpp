// I Can Fix Him - AI Game Jam 2026
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dialogue/FixHimDialogueSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "World/FixHimActing.h"
#include "World/FixHimGesture.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFixHimActingTest, "FixHim.Character.WyattActing",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFixHimActingTest::RunTest(const FString& Parameters)
{
	auto* Dialogue = NewObject<UFixHimDialogueSubsystem>(NewObject<UGameInstance>());
	Dialogue->ReloadDefinitions();
	const FHunkDefinition* Def = Dialogue->FindHunk(TEXT("wyatt"));
	if (!TestNotNull(TEXT("Script"), Def)) return false;
	const FString Path = Def->Mesh + TEXT(".") + FPaths::GetBaseFilename(Def->Mesh);
	auto* Model = LoadObject<USkeletalMesh>(nullptr, *Path);
	if (!TestNotNull(TEXT("Model"), Model)) return false;
	auto* Mesh = NewObject<USkeletalMeshComponent>();
	Mesh->SetSkeletalMesh(Model);
	FDialogueActing Body;
	if (!TestTrue(TEXT("Every pose, joint, line and beat resolves"), Body.Load(*Def, *Mesh))) return false;
	const int32 Wrist = Mesh->GetBoneIndex(TEXT("hand_r"));
	const int32 HandSlot = Body.Snapshot().IndexOfByPredicate([Wrist](const auto& Joint) { return Joint.MeshIndex == Wrist; });
	if (!TestTrue(TEXT("Wrist animated"), Body.Snapshot().IsValidIndex(HandSlot))) return false;
	const auto* Hand = &Body.Snapshot()[HandSlot];
	for (const auto& Joint : Body.Snapshot())
	{
		const FName Name = Mesh->GetBoneName(Joint.MeshIndex);
		TestTrue(TEXT("Only upper body, no facial descendants"), Name == TEXT("spine_01") ||
			(Mesh->BoneIsChildOf(Name, TEXT("spine_01")) && !Mesh->BoneIsChildOf(Name, TEXT("head"))));
	}
	FDialogueView View;
	View.HunkId = Def->Id;
	auto Show = [&](const TCHAR* Id, int32 Line)
	{
		View.NodeId = Id;
		View.LineIndex = Line;
		const auto& Spoken = Def->FindNode(View.NodeId)->Lines[Line];
		View.Gesture = Spoken.Gesture;
		View.Speaker = Spoken.Speaker;
		Body.Show(View);
	};
	const FVector Camera(0., 180., 165.);
	auto Focus = [&]() { return Body.GazeTarget(*Mesh, Camera); };
	TestTrue(TEXT("Initial eye contact"), Focus().Equals(Camera));
	Show(TEXT("v4_plug"), 0);
	Body.Advance(.3f, {});
	const FVector Plug = Mesh->GetComponentTransform().TransformPosition(FVector(14., 107., 109.));
	TestTrue(TEXT("Eyes on the cord"), Focus().Equals(Plug, .001));
	const FVector Fade = Body.GazeTarget(*Mesh, Camera, .5f);
	TestTrue(TEXT("Glasses clip takes over gradually"), !Fade.Equals(Plug, .001) && !Fade.Equals(Camera, .001));
	TestTrue(TEXT("Glasses clip gets full control"), Body.GazeTarget(*Mesh, Camera, 1.f).Equals(Camera));
	Show(TEXT("v4_no"), 0);
	Body.Advance(.01f, 0.f);
	TestTrue(TEXT("Voice start preserves gaze"), Focus().Equals(Plug, .001));
	Body.Advance(0.f, 2.f / 30.f);
	const FVector InterruptedLook = Focus();
	TestTrue(TEXT("Eyes in transit"), !InterruptedLook.Equals(Plug, .001) && !InterruptedLook.Equals(Camera, .001));
	Show(TEXT("v4_bossy"), 0);
	Body.Advance(0.f, {});
	TestTrue(TEXT("Skip preserves partial glance"), Focus().Equals(InterruptedLook, .001));
	Body.Advance(1.2f, {});
	TestTrue(TEXT("Shy glance resolves to player"), Focus().Equals(Camera));
	Body.Reset();
	Show(TEXT("v3_paper"), 1);
	Body.Advance(.30f, {});
	const FVector PageStart = Focus();
	Body.Advance(1.1f, {});
	TestTrue(TEXT("Read along the page"), Focus().X > PageStart.X + 25.);
	View.bIsReturn = true;
	Show(TEXT("v3_paper"), 1);
	Body.Advance(.22f, {});
	TestTrue(TEXT("Return restores the last line of print"), Focus().Z < PageStart.Z - 10.);
	View.bIsReturn = false;
	Body.Reset();
	TestTrue(TEXT("Exit releases eye direction"), Focus().Equals(Camera));

	// An unregistered component returns identity for every joint. Use a live
	// mesh so this test can distinguish a fingertip from an old world point.
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("Gesture test world"), World)) return false;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->RegisterComponentWithWorld(World);
	Mesh->RefreshBoneTransforms();
	const auto Right = Mesh->GetBoneIndex(TEXT("middle_02_r"));
	const auto Left = Mesh->GetBoneIndex(TEXT("middle_02_l"));
	auto JointPoint = [&](int32 Index) { return Mesh->GetBoneTransform(Index).GetLocation(); };
	TestFalse(TEXT("Distinct hand anchors"), JointPoint(Right).Equals(JointPoint(Left)));
	Show(TEXT("v4_house"), 1);
	Body.Advance(.4f, {});
	TestTrue(TEXT("Inspect right hand"), Focus().Equals(JointPoint(Right), .001));
	Body.Advance(1.4f, {});
	TestTrue(TEXT("Shift to left hand"), Focus().Equals(JointPoint(Left), .001));
	Mesh->SetWorldLocationAndRotation(FVector(71., -54., 87.), FRotator(0., 47., 0.));
	TestTrue(TEXT("Track the hand in world space"), Focus().Equals(JointPoint(Left), .001));
	Body.Advance(2.5f, {});
	TestTrue(TEXT("Return to right hand"), Focus().Equals(JointPoint(Right), .001));

	// Once the player holds on, the eyes lead the chin back to the player.
	// The whole chain from the torso to the fingers must keep the contact.
	Body.Reset();
	Show(TEXT("v3_hold"), 1);
	Body.Advance(1.2f, {});
	TestTrue(TEXT("Notice the hand that stayed"), Focus().Equals(JointPoint(Right), .001));
	const auto Held = Body.Snapshot();
	Show(TEXT("v3_hold"), 2);
	Body.Advance(0.f, 1.5f);
	TestTrue(TEXT("Look up at the player"), Focus().Equals(Camera, .001));
	bool bLiftedHead = false;
	for (int32 I = 0; I < Held.Num(); ++I)
	{
		const FName Bone = Mesh->GetBoneName(Held[I].MeshIndex);
		const auto& Current = Body.Snapshot()[I];
		if (Bone == TEXT("head"))
			bLiftedHead = Held[I].Offset.AngularDistance(Current.Offset) > .1;
		else if (Bone != TEXT("neck_01") && Bone != TEXT("neck_02"))
			TestTrue(TEXT("Hand stays put while he looks up"),
				Current.Offset.Equals(Held[I].Offset, 1.e-5) && Current.Pin == Held[I].Pin);
	}
	TestTrue(TEXT("Chin follows the glance"), bLiftedHead);
	Mesh->UnregisterComponent();
	World->DestroyWorld(false);
	Body.Reset();

	Show(TEXT("v4_shout"), 1);
	Body.Advance(2.f, {});
	const FQuat Firm = Hand->Offset;
	const FQuat IdleTwist(FVector::UpVector, .2);
	const auto* Spine = Body.Snapshot().FindByPredicate([&](const auto& Joint)
	{
		return Joint.MeshIndex == Mesh->GetBoneIndex(TEXT("spine_01"));
	});
	if (!TestNotNull(TEXT("Lower spine animated"), Spine)) return false;
	TestTrue(TEXT("Wrist ignores idle drift in held pose"), Hand->Apply(IdleTwist).Equals(Hand->Apply(FQuat::Identity)));
	TestFalse(TEXT("Torso still breathes"), Spine->Apply(IdleTwist).Equals(Spine->Apply(FQuat::Identity)));
	for (const TCHAR* Approach : {TEXT("v4_plug"), TEXT("v4_sayit"), TEXT("v4_whatwould")})
	{
		Body.Reset();
		Show(Approach, Def->FindNode(Approach)->Lines.Num()-1);
		Body.Advance(5.f, {});
		Show(TEXT("v4_no"), 0);
		Body.Advance(.4f, {});
		const FQuat Prepared = Hand->Offset;
		Body.Advance(.6f, {});
		TestTrue(TEXT("Prepared palm already in place on the word"), Prepared.AngularDistance(Hand->Offset) < .1);

		Body.Reset();
		Show(Approach, Def->FindNode(Approach)->Lines.Num()-1);
		Body.Advance(.24f, {});
		const FQuat Entry = Hand->Offset;
		FDialogueActing Preparing = Body;
		Preparing.Advance(2.f / 30.f, {});
		Show(TEXT("v4_no"), 0);
		TestTrue(TEXT("No snap on interruption"), Hand->Offset.Equals(Entry));
		TestFalse(TEXT("Voiced cue follows speech"), Body.VoiceKey().IsEmpty());
		Body.Advance(1.f, 0.f);
		TestTrue(TEXT("Only the outgoing preparation may continue before audio onset"),
			Hand->Offset.Equals(Preparing.Snapshot()[HandSlot].Offset, 1.e-5));
		Body.Advance(.01f, .15f);
		TestTrue(TEXT("Look back before the palm arrives"), Focus().Equals(Camera));
		Body.Advance(.01f, .4f);
		TestTrue(TEXT("Palm up within the word"), Hand->Offset.AngularDistance(Firm) > 1.);
		// From a half-finished preparation the palm has farther to travel.
		Body.Advance(0.f, .7f);
		const FQuat Stop = Hand->Offset;
		TestTrue(TEXT("Early advance reaches the same palm"), Stop.AngularDistance(Prepared) < .1);
		Body.Show(View);
		Body.Advance(1.f, {});
		TestTrue(TEXT("Held on redisplay"), Hand->Offset.AngularDistance(Stop) < .1);
		Show(TEXT("v4_no"), 1);
		Body.Advance(2.f, {});
		TestTrue(TEXT("Held through the flash"), Hand->Offset.AngularDistance(Stop) < .1);
		Show(TEXT("v4_no"), 2);
		Body.Advance(4.f, {});
		TestTrue(TEXT("Palm down for the decision"), Hand->Offset.Equals(Firm, 1.e-5));
	}
	for (const TCHAR* Reply : {TEXT("v4_down"), TEXT("v4_bossy"), TEXT("v4_shout")})
	{
		Show(TEXT("v4_no"), 0);
		Body.Advance(.17f, {});
		const FQuat Interrupted = Hand->Offset;
		Show(Reply, 0);
		Body.Advance(.001f, {});
		TestTrue(TEXT("Continuous early advance"), Hand->Offset.AngularDistance(Interrupted) < .01);
		Body.Advance(2.f, {});
	}
	View.bIsReturn = true;
	Show(TEXT("v4_no"), 2);
	Body.Advance(1.25f, {});
	TestTrue(TEXT("No repeat stop when returning"), Hand->Offset.Equals(Firm, 1.e-5));
	View.bIsReturn = false;
	Body.Reset();
	const auto Relaxed = Body.Snapshot();
	for (const TCHAR* Push : {TEXT("v1_flirt"), TEXT("v4_calm")})
	{
		Show(TEXT("v4_fs"), 0);
		Body.Advance(1.f, {});
		TestFalse(TEXT("Thumb up"), Hand->Offset.Equals(Firm));
		Show(Push, FString(Push) == TEXT("v4_calm") ? 1 : 0);
		Body.Advance(1.2f, {});
		for (int32 I = 0; I < Relaxed.Num(); ++I)
		{
			const auto& Joint = Body.Snapshot()[I];
			TestTrue(TEXT("Relaxed hands ready when the glasses clip fades"),
				Joint.Offset.Equals(Relaxed[I].Offset, 1.e-5) && Joint.Pin == Relaxed[I].Pin);
		}
		// Interrupt each push while the hand is rising towards the bridge.
		const FDialogueView Cue = View;
		FGlassesGesture Glasses;
		Glasses.Show(Cue);
		const float At = Glasses.bQuiet ? 18.f : 42.f;
		Glasses.Advance(At / 30.f);
		Show(Push, View.LineIndex + 1);
		Glasses.Show(View);
		FGlassesGesture FastRelease = Glasses;
		float Prior = Glasses.BodyFrame(), Speed = 1.f;
		for (int32 Tick = 0; Tick < 8; ++Tick)
		{
			TestFalse(TEXT("A cancelled reach cannot spark"), Glasses.Advance(1.f / 30.f));
			for (int32 Sub = 0; Sub < 4; ++Sub) FastRelease.Advance(1.f / 120.f);
			const float Next = Glasses.BodyFrame();
			TestEqual(TEXT("Same reach at 30 and 120 Hz"), Next, FastRelease.BodyFrame(), .0001f);
			TestEqual(TEXT("Same fade at 30 and 120 Hz"), Glasses.BodyWeight(), FastRelease.BodyWeight(), .0001f);
			TestTrue(TEXT("The reach slows continuously through the click"),
				Next > Prior && Next - Prior < Speed && Speed - (Next - Prior) < .2f);
			Speed = Next - Prior;
			Prior = Next;
		}
		TestEqual(TEXT("The effect clock stays cancelled"), Glasses.Frame, At, .0001f);
		Glasses.Advance(.2f);
		TestTrue(TEXT("Arm follows the glasses on a skip"), Glasses.Weight == 0.f && Glasses.BodyWeight() > 0.f);
		Glasses.Advance(.35f);
		TestEqual(TEXT("Arm fully released"), Glasses.BodyWeight(), 0.f);

		// A last-moment click should never sample the recoil or inspection.
		Glasses.Show(Cue);
		const float Contact = Glasses.bQuiet ? 42.f : 69.f;
		Glasses.Advance((Contact - .4f) / 30.f);
		Glasses.Show(View);
		TestFalse(TEXT("No event after a late skip"), Glasses.Advance(.15f));
		TestTrue(TEXT("The reach cannot cross contact"), Glasses.BodyFrame() <= Contact);
	}
	// Skip while releasing a close two-hand grip. The guide must not
	// displace either wrist at the beginning of the next interpolation.
	Body.Reset();
	Show(TEXT("v4_bossy"), 0);
	Body.Advance(1.55f, {});
	Show(TEXT("v4_bossy"), 1);
	Body.Advance(3.5f, {});
	const auto Grip = Body.Snapshot();
	Show(TEXT("v3_house"), 0);
	Body.Advance(0.f, {});
	for (int32 I = 0; I < Grip.Num(); ++I)
		TestTrue(TEXT("Close contact can be interrupted"), Grip[I].Offset.Equals(Body.Snapshot()[I].Offset, 1.e-5));

	// He stays tucked in through the second stage direction. Idle movement
	// still reaches the hands, and a later decision has a different bearing.
	Body.Reset();
	Show(TEXT("v1"), 0);
	Body.Advance(4.f, {});
	const auto Shy = Body.Snapshot();
	TestTrue(TEXT("Relaxed wrist follows the live idle"),
		Hand->Apply(IdleTwist).AngularDistance(Hand->Apply(FQuat::Identity)) > .1);
	Show(TEXT("v1"), 1);
	for (int32 Step = 0; Step < 60; ++Step)
	{
		Body.Advance(1.f / 30.f, {});
		for (int32 I = 0; I < Shy.Num(); ++I)
			TestTrue(TEXT("Continuing a rest does not replay the startle"),
				Shy[I].Offset.Equals(Body.Snapshot()[I].Offset, 1.e-5));
	}
	Show(TEXT("v4_no"), 4);
	Body.Advance(8.f, {});
	const int32 Head = Mesh->GetBoneIndex(TEXT("head"));
	const int32 HeadSlot = Shy.IndexOfByPredicate([Head](const auto& Joint) { return Joint.MeshIndex == Head; });
	if (!TestTrue(TEXT("Head participates in the rest"), Shy.IsValidIndex(HeadSlot))) return false;
	TestTrue(TEXT("Steady and shy differ even with the hands down"),
		Shy[HeadSlot].Offset.AngularDistance(Body.Snapshot()[HeadSlot].Offset) > .06);

	// Begin work in the same stance he held while waiting for the cord.
	// Two replies finish there. The embarrassed reply releases a sleeve.
	const auto Steady = Body.Snapshot();
	for (const TCHAR* Reply : {TEXT("v4_down"), TEXT("v4_shout"), TEXT("v4_bossy")})
	{
		const bool bSleeve = FString(Reply) == TEXT("v4_bossy");
		Show(Reply, 0);
		Body.Advance(2.f, {});
		Show(Reply, bSleeve ? 1 : 2);
		Body.Advance(bSleeve ? 97.2f / 30.f : 6.f, {});
		Show(TEXT("v4_fix"), 0);
		for (int32 Tick = 1; Tick <= 36; ++Tick)
		{
			Body.Advance(1.f / 30.f, {});
			if (bSleeve && Tick < 36) continue;
			for (int32 I = 0; I < Steady.Num(); ++I)
			{
				const auto& Joint = Body.Snapshot()[I];
				TestTrue(TEXT("No extra gesture between the decision and the repair"),
					Joint.Offset.Equals(Steady[I].Offset, 1.e-5) && FMath::IsNearlyEqual(Joint.Pin, Steady[I].Pin));
			}
		}
	}

	// Click just before and after the peak of a clearance arc. Neither
	// the approach nor the release should take a second trip over it.
	auto CheckArc = [&](const TCHAR* Node, int32 Line, float Peak, const TCHAR* Next, int32 NextLine)
	{
		Body.Reset();
		if (Line > 0)
		{
			Show(Node, Line - 1);
			Body.Advance(10.f, {});
		}
		Show(Node, Line);
		FDialogueActing JustAfter = Body;
		Body.Advance((Peak - .02f) / 30.f, {});
		JustAfter.Advance((Peak + .02f) / 30.f, {});
		Show(Next, NextLine);
		JustAfter.Show(View);
		double MaxDifference = 0.;
		for (int32 Tick = 0; Tick < 60; ++Tick)
		{
			Body.Advance(1.f / 30.f, {});
			JustAfter.Advance(1.f / 30.f, {});
			for (int32 I = 0; I < Shy.Num(); ++I)
				MaxDifference = FMath::Max(MaxDifference,
					Body.Snapshot()[I].Offset.AngularDistance(JustAfter.Snapshot()[I].Offset));
		}
		TestTrue(FString::Printf(TEXT("Continuous hand path on advancing %s line %d"), Node, Line),
			FMath::RadiansToDegrees(MaxDifference) < .6);
	};
	// Halfway between the keys, plus the 2.5-frame delay of the arm.
	CheckArc(TEXT("v4_bossy"), 0, 23.f, TEXT("v4_bossy"), 1);
	CheckArc(TEXT("v4_bossy"), 1, 106.5f, TEXT("v4_fix"), 0);
	CheckArc(TEXT("v2_sparking"), 1, 22.f, TEXT("v2_sparking"), 2);
	CheckArc(TEXT("v1_aside_dan"), 1, 103.5f, TEXT("v1_aside_dan"), 2);

	// The audio mixer reports whole blocks. An uneven clock must not produce
	// alternating long and short movement steps on a smooth reaching arm.
	Body.Reset();
	Show(TEXT("v1"), 4);
	Body.Advance(2.f, 2.f);
	FDialogueActing Even = Body;
	double WorstDrift = 0.;
	for (int32 F = 61; F <= 81; ++F)
	{
		const float Jitter = F % 2 ? -.32f : .32f;
		Body.Advance(1.f / 30.f, (F + Jitter) / 30.f);
		Even.Advance(1.f / 30.f, F / 30.f);
		for (int32 I = 0; I < Shy.Num(); ++I)
			WorstDrift = FMath::Max(WorstDrift, Even.Snapshot()[I].Offset.AngularDistance(Body.Snapshot()[I].Offset));
	}
	TestTrue(TEXT("Mixer blocks do not jerk the arm"), WorstDrift < .006);
	const FQuat Moving = Hand->Offset;
	Show(TEXT("v1_lights"), 0);
	Body.Advance(0.f, {});
	TestTrue(TEXT("Interrupting the introduction preserves the current wrist"), Moving.Equals(Hand->Offset, 1.e-5));
	Body.Advance(1.f / 30.f, {});
	const double Carry = Moving.AngularDistance(Hand->Offset);
	TestTrue(TEXT("The wrist decelerates through an early click"), Carry > .002 && Carry < .08);

	// Click as he brings his fingertips together. During the first three
	// frames the wrist is still finishing the grip, before the roll begins.
	Body.Reset();
	Show(TEXT("v1_aside_dan"), 1);
	Body.Advance(121.f / 30.f, {});
	const FQuat Closing = Hand->Offset;
	Even = Body;
	Even.Advance(5.f / 30.f, {});
	const double ToContact = Closing.AngularDistance(Even.Snapshot()[HandSlot].Offset);
	Show(TEXT("v1_aside_dan"), 2);
	Body.Advance(3.f / 30.f, {});
	const double Travel = Closing.AngularDistance(Hand->Offset);
	TestTrue(TEXT("An early roll continues toward contact without overshooting"), Travel > .5 * ToContact && Travel <= ToContact);

	// His hands are still falling from the laugh when the next voice starts.
	// Two mixer startup frames should continue the release with decreasing speed.
	Body.Reset();
	Show(TEXT("v4_more"), 0);
	Body.Advance(74.f / 30.f, {});
	const FQuat Laugh = Hand->Offset;
	Show(TEXT("v4_more"), 1);
	FDialogueActing Fast = Body;
	Body.Advance(1.f / 30.f, 0.f);
	const FQuat Falling = Hand->Offset;
	Body.Advance(1.f / 30.f, 0.f);
	const double FirstStep = Laugh.AngularDistance(Falling);
	const double SecondStep = Falling.AngularDistance(Hand->Offset);
	TestTrue(TEXT("The hands ease down while speech loads"), FirstStep > SecondStep && SecondStep > .0001);
	TestTrue(TEXT("A continued descent keeps most of its speed across the line"), SecondStep > .8 * FirstStep);

	// Compare the same descent at 30 and 120 Hz, including the mixer delay.
	for (int32 Tick = 1; Tick <= 120; ++Tick)
	{
		const float Sound = FMath::Max(0, Tick - 8) / 120.f;
		Fast.Advance(1.f / 120.f, Sound);
		if (Tick < 8 || Tick % 4 != 0) continue;
		if (Tick > 8) Body.Advance(1.f / 30.f, Sound);
		for (int32 I = 0; I < Shy.Num(); ++I)
			TestTrue(TEXT("The same wrist release and posture at 30 and 120 Hz"),
				Fast.Snapshot()[I].Offset.Equals(Body.Snapshot()[I].Offset, 1.e-5) &&
				FMath::IsNearlyEqual(Fast.Snapshot()[I].Pin, Body.Snapshot()[I].Pin, 1.e-5f));
	}

	// A very early click into the silent flash should finish the same warning.
	// Compare the whole motion with uninterrupted playback, including fingers.
	Body.Reset();
	Show(TEXT("v4_whatwould"), 1);
	Body.Advance(1.1f, {});
	Show(TEXT("v4_no"), 0);
	Body.Advance(.26f, {});
	Even = Body;
	Show(TEXT("v4_no"), 1);
	TestTrue(TEXT("Silent hold releases the old voice"), Body.VoiceKey().IsEmpty());
	for (int32 Tick = 0; Tick < 30; ++Tick)
	{
		Body.Advance(1.f / 30.f, {});
		Even.Advance(1.f / 30.f, {});
		for (int32 I = 0; I < Shy.Num(); ++I)
			TestTrue(TEXT("Palm continues into the flash without braking"),
				Even.Snapshot()[I].Offset.Equals(Body.Snapshot()[I].Offset, 1.e-5));
	}

	// Check the silent fallback at every line, including lines with no body keys.
	// A single long tick must land at the same hold as many small ticks.
	int32 Count = 0, Voiced = 0;
	for (const auto& Node : Def->Nodes)
	{
		for (int32 Line = 0; Line < Node.Value.Lines.Num(); ++Line)
		{
			Body.Reset();
			Show(*Node.Key, Line);
			if (View.Speaker == EDialogueSpeaker::Hunk)
			{
				if (Body.VoiceKey().IsEmpty())
				{
					AddError(FString::Printf(TEXT("Missing spoken performance at %s line %d"), *Node.Key, Line));
					return false;
				}
				++Voiced;
			}
			Body.Advance(30.f, {});
			const FVector ExpectedLook = Focus();
			if (Line == Node.Value.Lines.Num() - 1 && !Node.Value.Choices.IsEmpty())
				TestTrue(TEXT("Waiting for a choice restores eye contact"), ExpectedLook.Equals(Camera));
			const auto Expected = Body.Snapshot();
			Body.Reset();
			Show(*Node.Key, Line);
			for (int32 Tick = 0; Tick < 600; ++Tick)
			{
				Body.Advance(1.f / 30.f, {});
				for (const auto& Joint : Body.Snapshot())
				{
					if (Joint.Offset.ContainsNaN() || !Joint.Offset.IsNormalized() ||
						!FMath::IsWithinInclusive(Joint.Pin, 0.f, 1.f))
					{
						AddError(FString::Printf(TEXT("Invalid joint at %s line %d frame %d"), *Node.Key, Line, Tick + 1));
						return false;
					}
				}
			}
			TestTrue(TEXT("Gaze lands on the same hold at both rates"), Focus().Equals(ExpectedLook, .001));
			TestTrue(TEXT("Completed track releases the audio clock"), Body.VoiceKey().IsEmpty());
			for (int32 I = 0; I < Expected.Num(); ++I)
			{
				if (!Body.Snapshot()[I].Offset.Equals(Expected[I].Offset, 1.e-5))
				{
					AddError(FString::Printf(TEXT("Frame-dependent hold at %s line %d"), *Node.Key, Line));
					return false;
				}
			}
			++Count;
		}
	}
	AddInfo(FString::Printf(TEXT("Verified body playback through %d script lines, %d spoken"), Count, Voiced));
	return true;
}
#endif
