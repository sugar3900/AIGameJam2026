// I Can Fix Him - AI Game Jam 2026
#include "World/FixHimFace.h"
#include "World/FixHimGesture.h"
#include "ICanFixHim.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dialogue/DialogueTypes.h"
#include "Dialogue/FixHimVoiceSubsystem.h"
#include "Misc/Base64.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	const FName MouthChannels[] = { TEXT("jawOpen"), TEXT("mouthWide"), TEXT("mouthFunnel"),
		TEXT("mouthPucker"), TEXT("mouthPress"), TEXT("mouthF") };
	constexpr int32 MouthStride = UE_ARRAY_COUNT(MouthChannels);
	constexpr int32 SpeechRate = 50;
}

void FFixHimFace::LoadSpeech(const FString& Id, const USkeletalMeshComponent& Mesh)
{
	Speech.Reset();
	const FString Path = FPaths::ProjectContentDir() / TEXT("ICanFixHim/Data/Speech") / (Id + TEXT(".json"));
	FString Data;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Data, *Path)) return;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Data), Root) || !Root) return;
	for (const FName Name : MouthChannels)
	{
		if (!Mesh.GetSkeletalMeshAsset()->FindMorphTarget(Name))
		{
			UE_LOG(LogFixHim, Warning, TEXT("%s missing speech morph %s"), *Id, *Name.ToString());
			return;
		}
	}
	for (const auto& Pair : Root->Values)
	{
		const TSharedPtr<FJsonObject>* Entry;
		const TArray<TSharedPtr<FJsonValue>>* Beats;
		FString Encoded;
		FSpeech Track;
		if (!Pair.Value->TryGetObject(Entry) || !(*Entry)->TryGetNumberField(TEXT("seconds"), Track.Seconds) ||
			!(Track.Seconds > 0.f) || !(*Entry)->TryGetStringField(TEXT("mouth"), Encoded) ||
			!FBase64::Decode(Encoded, Track.Mouth) || Track.Mouth.Num() % MouthStride != 0 ||
			Track.Mouth.Num() / MouthStride < Track.Seconds * SpeechRate ||
			!(*Entry)->TryGetArrayField(TEXT("beats"), Beats)) continue;
		for (const auto& Value : *Beats)
		{
			const TArray<TSharedPtr<FJsonValue>>* Fields;
			FBeat Beat;
			if (!Value->TryGetArray(Fields) || Fields->Num() != 3 ||
				!(*Fields)[0]->TryGetNumber(Beat.Start) || !(*Fields)[1]->TryGetString(Beat.Pose) ||
				!(*Fields)[2]->TryGetNumber(Beat.Blend) || !Poses.Contains(Beat.Pose) ||
				Beat.Start < 0.f || Beat.Start >= Track.Seconds || Beat.Blend <= 0.f) break;
			Track.Beats.Add(MoveTemp(Beat));
		}
		if (Track.Beats.Num() == Beats->Num()) Speech.Add(FString(*Pair.Key), MoveTemp(Track));
	}
}

void FFixHimFace::Speak(FPose& Weights, const FSpeech& Track, float Time)
{
	const float Frame = Time * SpeechRate;
	const int32 Last = Track.Mouth.Num() / MouthStride - 1;
	const int32 A = FMath::Clamp(FMath::FloorToInt(Frame), 0, Last);
	const int32 B = FMath::Min(A + 1, Last);
	const float Mix = FMath::SmoothStep(0.f, .055f, Time) * FMath::SmoothStep(0.f, .1f, Track.Seconds - Time);
	for (int32 I = 0; I < MouthStride; ++I)
	{
		const float Sample = FMath::Lerp(float(Track.Mouth[A * MouthStride + I]),
			float(Track.Mouth[B * MouthStride + I]), Frame - A) / 255.f;
		float& Value = Weights.FindOrAdd(MouthChannels[I]);
		Value = FMath::Lerp(Value, Sample, Mix);
	}
	// Retain the smile in the corners while letting a P, B or M close the lips.
	if (float* Shadow = Weights.Find(TEXT("Tooth Shadow"))) *Shadow *= 1.f - Mix;
	const float Teeth = Weights.FindRef(TEXT("mouthSmileTeeth"));
	Weights.Add(TEXT("mouthSmileTeeth"), Teeth * (1.f - Mix));
	const float Scale = FMath::Lerp(1.f, .78f - .44f * Weights.FindRef(TEXT("mouthPucker")), Mix);
	for (FName Name : { FName(TEXT("mouthSmileLeft")), FName(TEXT("mouthSmileRight")) })
	{
		float& Corner = Weights.FindOrAdd(Name);
		Corner = FMath::Max(Corner, .9f * Teeth * Mix) * Scale;
	}
	Weights.FindOrAdd(TEXT("mouthFrownLeft")) *= Scale;
	Weights.FindOrAdd(TEXT("mouthFrownRight")) *= Scale;
}

bool FFixHimFace::Load(const FHunkDefinition& Def, const USkeletalMeshComponent& Mesh)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("ICanFixHim/Data/Expressions") / (Def.Id + TEXT(".json"));
	FString Data;
	TSharedPtr<FJsonObject> Root;
	const TSharedPtr<FJsonObject> *Library, *Tracks;
	if (!FFileHelper::LoadFileToString(Data, *Path) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Data), Root) || !Root ||
		!Root->TryGetObjectField(TEXT("poses"), Library) || !Root->TryGetObjectField(TEXT("cues"), Tracks))
	{
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>* Center;
	if (Root->TryGetArrayField(TEXT("eye_center_cm"), Center))
	{
		HeadIndex = Mesh.GetBoneIndex(TEXT("head"));
		if (HeadIndex == INDEX_NONE || Center->Num() != 3 ||
			!(*Center)[0]->TryGetNumber(EyeCenter.X) || !(*Center)[1]->TryGetNumber(EyeCenter.Y) ||
			!(*Center)[2]->TryGetNumber(EyeCenter.Z)) return false;
		ReferenceHead = FTransform(Mesh.GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(HeadIndex));
		FingerIndex = Mesh.GetBoneIndex(TEXT("index_03_r"));
		if (FingerIndex != INDEX_NONE)
		{
			const FTransform Finger(Mesh.GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(FingerIndex));
			LocalPad = Finger.InverseTransformPosition(FGlassesGesture::Pad);
		}
	}
	FPose Channels;
	for (const auto& Pair : (*Library)->Values)
	{
		const TSharedPtr<FJsonObject>* Pose;
		if (!Pair.Value->TryGetObject(Pose)) return false;
		FPose& Controls = Poses.Add(FString(*Pair.Key));
		for (const auto& Control : (*Pose)->Values)
		{
			double Value;
			if (!Control.Value->TryGetNumber(Value) || !FMath::IsFinite(Value)) return false;
			const FName Name(*Control.Key);
			Controls.Add(Name, float(Value));
			Channels.Add(Name, 0.f);
		}
	}
	if (!Poses.Contains(TEXT("Neutral"))) return false;
	// Refuse a partial rig, including missing corrective shapes on an older mesh.
	Evaluate(Channels, 0.f);
	for (const auto& Channel : Channels)
	{
		if (!Mesh.GetSkeletalMeshAsset()->FindMorphTarget(Channel.Key))
		{
			UE_LOG(LogFixHim, Warning, TEXT("%s missing morph %s"), *Def.Id, *Channel.Key.ToString());
			return false;
		}
	}
	for (const auto& Pair : (*Tracks)->Values)
	{
		const FDialogueNode* Script = Def.FindNode(FString(*Pair.Key));
		TArray<FString> Names;
		if (!Script || !(*Tracks)->TryGetStringArrayField(Pair.Key, Names) || Names.Num() != Script->Lines.Num())
		{
			UE_LOG(LogFixHim, Warning, TEXT("%s: skipping outdated face cues for %s"), *Def.Id, *Pair.Key);
			continue;
		}
		TArray<FCue>& Track = Cues.Add(FString(*Pair.Key));
		for (const FString& Name : Names)
		{
			FCue Cue;
			if (!Name.Split(TEXT(">"), &Cue.Start, &Cue.Hold)) Cue.Start = Cue.Hold = Name;
			if (!Poses.Contains(Cue.Start) || !Poses.Contains(Cue.Hold)) return false;
			Track.Add(MoveTemp(Cue));
		}
	}
	LoadBlush(*Root);
	FaceSlot = Mesh.GetMaterialIndex(TEXT("Wyatt_Face"));
	LoadSpeech(Def.Id, Mesh);
	TrimSlot = Mesh.GetMaterialIndex(TEXT("Wyatt_Trim"));
	return !Cues.IsEmpty();
}

void FFixHimFace::LoadBlush(const FJsonObject& Root)
{
	const TSharedPtr<FJsonObject>* Tracks;
	if (!Root.TryGetObjectField(TEXT("blush"), Tracks)) return;
	for (const auto& Pair : (*Tracks)->Values)
	{
		auto* Track = Cues.Find(FString(*Pair.Key));
		const TSharedPtr<FJsonObject>* Lines;
		if (!Track || !Pair.Value->TryGetObject(Lines)) continue;
		for (const auto& Entry : (*Lines)->Values)
		{
			const TArray<TSharedPtr<FJsonValue>>* Keys;
			int32 Index;
			if (!LexTryParseString(Index, *Entry.Key) || !Track->IsValidIndex(Index) ||
				!Entry.Value->TryGetArray(Keys)) continue;
			TArray<FBlushKey> Parsed;
			float Previous = 0.f;
			for (const auto& Key : *Keys)
			{
				const TArray<TSharedPtr<FJsonValue>>* Fields;
				FBlushKey Mark;
				if (!Key->TryGetArray(Fields) || Fields->Num() != 2 ||
					!(*Fields)[0]->TryGetNumber(Mark.Frame) || !(*Fields)[1]->TryGetNumber(Mark.Amount) ||
					!FMath::IsFinite(Mark.Frame) || Mark.Frame <= Previous ||
					!FMath::IsWithinInclusive(Mark.Amount, 0.f, 1.f)) break;
				Parsed.Add(Mark);
				Previous = Mark.Frame;
			}
			if (Parsed.Num() == Keys->Num()) (*Track)[Index].Blush = MoveTemp(Parsed);
		}
	}
}

void FFixHimFace::SetBlush(float Amount, float Seconds)
{
	BlushFrom = Blush;
	BlushFrame = 0.f;
	Warmth = {{FMath::Max(0.f, Seconds * 30.f), FMath::Clamp(Amount, 0.f, 1.f)}};
}

void FFixHimFace::TickBlush(USkeletalMeshComponent& Mesh, float Seconds)
{
	if (Warmth.IsEmpty()) return;
	BlushFrame += Seconds * 30.f;
	FBlushKey A{0.f, BlushFrom};
	for (const auto& B : Warmth)
	{
		if (BlushFrame < B.Frame)
		{
			Blush = FMath::Lerp(A.Amount, B.Amount, FMath::SmoothStep(A.Frame, B.Frame, BlushFrame));
			break;
		}
		Blush = B.Amount;
		A = B;
	}
	if (BlushFrame >= Warmth.Last().Frame) Warmth.Reset();
	if (FaceSlot != INDEX_NONE)
		if (auto* Skin = Cast<UMaterialInstanceDynamic>(Mesh.GetMaterial(FaceSlot)))
			Skin->SetScalarParameterValue(TEXT("Blush"), Blush);
}

void FFixHimFace::UpdateTeeth(USkeletalMeshComponent& Mesh, const FPose& Weights) const
{
	if (TrimSlot == INDEX_NONE) return;
	// SetForm owns this instance. Only the two enamel swatches respond to ToothLight.
	if (auto* Trim = Cast<UMaterialInstanceDynamic>(Mesh.GetMaterial(TrimSlot)))
	{
		// Measured vertical separation of the middle lip vertices in Wyatt.blend, in cm.
		const float Gap = 1.477f * Weights.FindRef(TEXT("jawOpen")) + .760f * Weights.FindRef(TEXT("mouthSmileTeeth"));
		// The lifted lower lip in a gasp covers the bottom row even with the jaw open.
		const float Exposure = (1.f - Weights.FindRef(TEXT("Tooth Shadow"))) * FMath::SmoothStep(0.f, .76f, Gap);
		const float Light = FMath::Lerp(.14f, 1.f, Exposure);
		Trim->SetScalarParameterValue(TEXT("ToothLight"), Light);
	}
}

void FFixHimFace::BlendTo(const FString& Name, float Seconds)
{
	// Start at the actual intermediate controls if a line was skipped mid-transition.
	From = Current;
	Target = Name;
	Elapsed = 0.f;
	Duration = Seconds;
}

void FFixHimFace::BeginArrival(USkeletalMeshComponent& Mesh, const FEncounterGesture& Motion)
{
	// Send the opening pose with the first render state. Starting with an empty
	// face and blending during pre-roll can flip UE's GPU morph buffers before
	// the first one has been filled.
	BlinkTime = -2.9f;
	BlendTo(TEXT("Neutral"), 0.f);
	Tick(Mesh, 0.f, {}, nullptr, {}, &Motion);
}

void FFixHimFace::Show(const FDialogueView& View)
{
	if (Line == View.LineIndex && Node == View.NodeId && !View.bIsReturn) return;
	if (Line == INDEX_NONE) BlinkTime = -FMath::FRandRange(1.8f, 3.8f);
	bReturning = View.bIsReturn;
	Line = View.LineIndex;
	Node = View.NodeId;
	NextBeat = 0;
	ActiveKey = !bReturning && View.Speaker == EDialogueSpeaker::Hunk
		? UFixHimVoiceSubsystem::MakeKey(View.HunkId, Node, Line) : FString();
	const TArray<FCue>* Track = Cues.Find(Node);
	const FCue Neutral{TEXT("Neutral"), TEXT("Neutral"), {}};
	const FCue& Cue = Track && Track->IsValidIndex(Line) ? (*Track)[Line] : Neutral;
	// Own the material separately from expression and speech beats. On a
	// topic return, settle directly into the held colour without replaying it.
	if (Cue.Blush.IsEmpty()) SetBlush(0.f, 1.15f);
	else if (bReturning) SetBlush(Cue.Blush.Last().Amount, .45f);
	else
	{
		BlushFrom = Blush;
		BlushFrame = 0.f;
		Warmth = Cue.Blush;
	}
	const bool bAccent = !View.bIsReturn && Cue.Start != Cue.Hold;
	Next = bAccent ? Cue.Hold : FString();
	BlendTo(bAccent ? Cue.Start : Cue.Hold, bAccent ? .18f : .32f);
}

void FFixHimFace::Evaluate(FPose& W, float Blink)
{
	// Wyatt.blend uses sin/cos corrective targets for rotations, including signed cross terms.
	// Evaluate AFTER interpolation. Linear interpolation of baked arcs cuts through the eyeball.
	const float Yaw = W.FindRef(TEXT("Gaze X")), Pitch = W.FindRef(TEXT("Gaze Z"));
	W.Remove(TEXT("Tooth Shadow")); // Already applied to the trim material.
	W.Remove(TEXT("Gaze X"));
	W.Remove(TEXT("Gaze Z"));
	float X, Z, U, V;
	FMath::SinCos(&X, &U, FMath::DegreesToRadians(Yaw));
	FMath::SinCos(&Z, &V, FMath::DegreesToRadians(Pitch));
	U -= 1.f;
	V -= 1.f;
	W.Add(TEXT("Gaze_Horizontal"), X);
	W.Add(TEXT("Gaze_Horizontal_arc"), U);
	W.Add(TEXT("Gaze_Vertical"), Z);
	W.Add(TEXT("Gaze_Vertical_arc"), V);
	W.Add(TEXT("Gaze_Yaw_and_pitch"), X * Z);
	W.Add(TEXT("Gaze_Yaw_and_pitch_arc"), X * V);
	W.Add(TEXT("Gaze_Pitch_and_yaw_arc"), U * Z);
	W.Add(TEXT("Gaze_Combined_arcs"), U * V);
	// In a gasp the upper lids retract even while the irises turn down.
	// Sample the existing lift along the lid-follow path, including the lashes.
	float Lift = 0.f;
	W.RemoveAndCopyValue(TEXT("Lid Lift"), Lift);
	const float Follow = FMath::Lerp(-.023f * Pitch + .00062f * Pitch * Pitch, -.28f, Lift);
	auto Lid = [&](FName Close, FName Arc, FName Track, FName Squint, FName Wide, FName SquintFix, FName WideFix)
	{
		const float B = FMath::Lerp(W.FindRef(Close), 1.f, Blink);
		W.Add(Close, B);
		W.Add(Arc, 4.f * B * (1.f - B));
		W.Add(Track, (1.f - B) * Follow);
		W.Add(SquintFix, W.FindRef(Squint) * B * (2.f - B));
		W.Add(WideFix, W.FindRef(Wide) * B * (2.f - B));
	};
	Lid(TEXT("eyeBlinkRight"), TEXT("Lid_arc_R"), TEXT("Lid_follow_R"), TEXT("eyeSquintRight"), TEXT("eyeWideRight"),
		TEXT("Blink_compensation_eyeSquintRight"), TEXT("Blink_compensation_eyeWideRight"));
	Lid(TEXT("eyeBlinkLeft"), TEXT("Lid_arc_L"), TEXT("Lid_follow_L"), TEXT("eyeSquintLeft"), TEXT("eyeWideLeft"),
		TEXT("Blink_compensation_eyeSquintLeft"), TEXT("Blink_compensation_eyeWideLeft"));
}

FVector2D FFixHimFace::GazeAngles(const USkeletalMeshComponent& Mesh, const FVector& Point) const
{
	// Undo the animated head transform, then express the target in the reference mesh's gaze axes.
	// +Y is forward, +X is Wyatt's left, +Z is up. The eyes share a pair of rotation controls.
	const FVector Local = Mesh.GetBoneTransform(HeadIndex).InverseTransformPosition(Point);
	const FVector Aim = ReferenceHead.TransformPosition(Local) - EyeCenter;
	if (Aim.Y <= 0.) return FVector2D::ZeroVector;
	return FVector2D(FMath::RadiansToDegrees(FMath::Atan2(Aim.X, Aim.Y)),
		FMath::RadiansToDegrees(FMath::Atan2(Aim.Z, Aim.Size2D())));
}

void FFixHimFace::InspectFinger(const USkeletalMeshComponent& Mesh, const FGlassesGesture& Gesture, FPose& W) const
{
	// Brace before the bridge stops, then open his eyes when nothing happens.
	const float Brace = Gesture.Pulse(30, 40, 43, 51);
	const float Study = Gesture.Pulse(44, 54, 75, 90);
	const float Relief = Gesture.Pulse(78, 91, 96, 111);
	auto Blend = [&](FName Name, float To, float Amount)
	{
		float& Value = W.FindOrAdd(Name);
		Value = FMath::Lerp(Value, To, Amount);
	};
	for (FName Lid : {FName(TEXT("eyeBlinkLeft")), FName(TEXT("eyeBlinkRight"))})
	{
		Blend(Lid, .52f, Brace);
		Blend(Lid, .04f, Study);
	}
	Blend(TEXT("eyeWideLeft"), .23f, Study);
	Blend(TEXT("eyeWideRight"), .23f, Study);
	Blend(TEXT("browOuterUpRight"), .72f, Study);
	Blend(TEXT("browDownLeft"), .40f, Study);
	Blend(TEXT("browOuterUpLeft"), .55f, Relief);
	// Keep speech in charge if the reader advances into the next line.
	if (ActiveKey.IsEmpty())
	{
		const float Pause = Gesture.Pulse(12, 31, 75, 91);
		Blend(TEXT("mouthSmileLeft"), .02f, Pause);
		Blend(TEXT("mouthSmileRight"), .02f, Pause);
		Blend(TEXT("jawOpen"), .095f, Study);
		Blend(TEXT("mouthSmileLeft"), .76f, Relief);
	}
	// The eyes move before the chin. Release gaze before the arm drops.
	const float Track = Gesture.Pulse(51, 56, 78, 84);
	if (Track > 0.f && FingerIndex != INDEX_NONE && HeadIndex != INDEX_NONE)
	{
		const FVector Pad = Mesh.GetBoneTransform(FingerIndex).TransformPosition(LocalPad);
		const FVector2D Aim = GazeAngles(Mesh, Pad);
		Blend(TEXT("Gaze X"), FMath::Clamp(float(Aim.X), -12.f, 12.f), Track);
		Blend(TEXT("Gaze Z"), FMath::Clamp(float(Aim.Y), -8.f, 8.f), Track);
	}
}

float FFixHimFace::StageFace(FPose& Weights, const FEncounterGesture& Motion) const
{
	const float F = Motion.Frame;
	const float Alpha = Motion.Weight();
	auto Ramp = [F](float A, float B) { return FMath::SmoothStep(A, B, F); };
	auto Look = [&](float X, float Z, float Amount)
	{
		for (FName Key : { FName(TEXT("Gaze X")), FName(TEXT("Gaze Z")) })
		{
			float& Angle = Weights.FindOrAdd(Key);
			Angle = FMath::Lerp(Angle, Key == TEXT("Gaze X") ? X : Z, Amount * Alpha);
		}
	};
	auto Pose = [&](const TCHAR* Name, float Amount)
	{
		const FPose* Goal = Poses.Find(Name);
		if (!Goal || Amount <= 0.f) return;
		for (const auto& Pair : *Goal) Weights.FindOrAdd(Pair.Key);
		for (auto& Pair : Weights)
			if (Pair.Key != TEXT("Gaze X") && Pair.Key != TEXT("Gaze Z"))
				Pair.Value = FMath::Lerp(Pair.Value, Goal->FindRef(Pair.Key), Amount * Alpha);
	};
	using EClip = FEncounterGesture::EClip;
	switch (Motion.Clip)
	{
	case EClip::Arrive:
		Pose(TEXT("Surprised"), .85f * (1.f - Ramp(17, 34)));
		Pose(TEXT("Alert"), .86f * (Ramp(22, 34) - Ramp(42, 54)));
		Look(1.f, -7.f, 1.f - Ramp(29, 36));
		return Ramp(17, 21) - Ramp(25, 31);
	case EClip::Sleeve:
	{
		// Keep the held dialogue smile under the performance. His eyes lead
		// the turn back, then the crooked smile arrives as he lowers his arm.
		Pose(TEXT("Alert"), 1.f - Ramp(67, 80));
		const float Discovery = Ramp(6, 13) - Ramp(25, 33);
		const float Rebound = Ramp(39, 44) - Ramp(45, 49);
		Pose(TEXT("Flustered"), .7f * (Ramp(26, 34) - Ramp(42, 48)));
		Pose(TEXT("Gasp"), Discovery + .84f * Rebound);
		Pose(TEXT("Concerned"), .86f * (Ramp(45, 49) - Ramp(54, 63)));
		Look(7.f, -8.f, Ramp(1, 7) - Ramp(65, 73));
		return Alpha * (.37f * (Ramp(33, 37) - Ramp(37, 41)) + Ramp(46, 49) - Ramp(52, 58));
	}
	case EClip::Depart:
		Pose(TEXT("Welcome"), .81f * (1.f - Ramp(24, 41)));
		Look(-11.f, 4.f, Ramp(21, 26));
		return Alpha * (Ramp(28, 31) - Ramp(31, 36));
	case EClip::Farewell:
		Look(0.f, -6.f, Ramp(19, 30) - Ramp(34, 42));
		return Alpha * (Ramp(24, 30) - Ramp(34, 42));
	default:
		return 0.f;
	}
}

void FFixHimFace::Tick(USkeletalMeshComponent& Mesh, float DeltaSeconds, TOptional<FVector> Camera, const FGlassesGesture* Gesture,
	TOptional<float> Playback, const FEncounterGesture* Motion)
{
	TickBlush(Mesh, DeltaSeconds);
	if (Target.IsEmpty()) return;
	const bool bMoving = Elapsed < Duration;
	Elapsed += DeltaSeconds;
	BlinkTime += DeltaSeconds;
	const FSpeech* Clip = Playback.IsSet() ? Speech.Find(ActiveKey) : nullptr;
	if (Clip)
	{
		// Advance through missed cues on a hitch. Never restart a beat on a mixer correction.
		while (Clip->Beats.IsValidIndex(NextBeat) && Clip->Beats[NextBeat].Start <= *Playback)
		{
			const FBeat& Beat = Clip->Beats[NextBeat++];
			Next.Reset();
			BlendTo(Beat.Pose, Beat.Blend);
			Elapsed = *Playback - Beat.Start;
		}
	}
	if (!Next.IsEmpty() && Elapsed >= .45f)
	{
		BlendTo(Next, .3f);
		Next.Reset();
	}
	// Settle into a held smile so a slow reader never sees the startled expression return.
	if (Gesture && !Gesture->bQuiet && Gesture->bPlaying && Gesture->Frame >= 80.f && Target != TEXT("Bashful") && Poses.Contains(TEXT("Bashful")))
	{
		BlendTo(TEXT("Bashful"), .68f);
		BlinkTime = -FMath::FRandRange(2.7f, 5.3f);
	}
	const bool bTrack = HeadIndex != INDEX_NONE && Camera.IsSet();
	if (!Speech.Contains(ActiveKey) && (!Gesture || Gesture->Weight == 0.f) && !bTrack &&
		(!Motion || Motion->Weight() == 0.f) && !bMoving && Elapsed >= Duration && BlinkTime < 0.f) return;
	const float Alpha = FMath::SmoothStep(0.f, Duration, Elapsed);
	const FPose& Goal = Poses.FindChecked(Target);
	Current = Goal;
	// A shy glance is a short accent, never a gaze held off-camera while waiting for a reply.
	// Fade the destination only so interrupting the line preserves its current gaze.
	if (bTrack)
	{
		const float Glance = bReturning ? 0.f : 1.f - FMath::SmoothStep(.32f, .95f, Elapsed);
		if (float* X = Current.Find(TEXT("Gaze X"))) *X *= Glance;
		if (float* Z = Current.Find(TEXT("Gaze Z"))) *Z *= Glance;
	}
	if (Alpha < 1.f)
	{
		for (const auto& Pair : From) Current.FindOrAdd(Pair.Key);
		for (auto& Pair : Current) Pair.Value = FMath::Lerp(From.FindRef(Pair.Key), Pair.Value, Alpha);
	}
	// Close rapidly and reopen more slowly. Keep an authored wink or laugh readable.
	if (BlinkTime >= .24f || Current.FindRef(TEXT("eyeBlinkRight")) > .6f || Current.FindRef(TEXT("eyeBlinkLeft")) > .6f)
	{
		BlinkTime = -FMath::FRandRange(2.7f, 5.3f);
	}
	// Keep the contact visible and let the spark motivate the blink.
	if (Gesture && Gesture->bPlaying && Gesture->Frame >= (Gesture->bQuiet ? 26.f : 48.f)
		&& Gesture->Frame < (Gesture->bQuiet ? 84.f : 79.f)) BlinkTime = -1.f;
	// The pat and the press supply both blinks. Protect the look back while
	// the arms settle, even if a reader has advanced to the second card.
	if (Motion && Motion->Clip == FEncounterGesture::EClip::Sleeve && Motion->Release < 0.f)
		BlinkTime = -1.f;
	const float Blink = BlinkTime < .09f ? FMath::SmoothStep(0.f, .09f, BlinkTime)
		: 1.f - FMath::SmoothStep(.115f, .24f, BlinkTime);
	FPose Weights = Current;
	if (bTrack)
	{
		const FVector2D Aim = GazeAngles(Mesh, Camera.GetValue());
		Weights.Add(TEXT("Gaze X"), FMath::Clamp(float(Aim.X) + Current.FindRef(TEXT("Gaze X")), -12.f, 12.f));
		Weights.Add(TEXT("Gaze Z"), FMath::Clamp(float(Aim.Y) + Current.FindRef(TEXT("Gaze Z")), -8.f, 8.f));
	}
	float Flinch = 0.f;
	if (Gesture && Gesture->bQuiet && Gesture->Weight > 0.f)
	{
		InspectFinger(Mesh, *Gesture, Weights);
	}
	else if (Gesture && Gesture->Weight > 0.f)
	{
		// Meet the player's eyes and ease into the small smile before the finger arrives.
		const float Smile = Gesture->Pulse(32, 54, 68, 72);
		Flinch = Gesture->Pulse(69, 72, 76, 83);
		if (const FPose* Shy = Poses.Find(TEXT("Bashful")))
		{
			for (const auto& Pair : *Shy) Weights.FindOrAdd(Pair.Key);
			for (auto& Pair : Weights)
			{
				if (Pair.Key != TEXT("Gaze X") && Pair.Key != TEXT("Gaze Z"))
					Pair.Value = FMath::Lerp(Pair.Value, Shy->FindRef(Pair.Key), Smile);
			}
		}
		// Looking over the slipped frames needs more lid clearance than the resting smile.
		for (FName Name : {FName(TEXT("eyeBlinkLeft")), FName(TEXT("eyeBlinkRight"))})
			Weights.FindOrAdd(Name) *= 1.f - .57f * Smile;
		for (FName Name : {FName(TEXT("eyeWideLeft")), FName(TEXT("eyeWideRight"))})
			Weights.FindOrAdd(Name) += .22f * Smile;
		float& Pitch = Weights.FindOrAdd(TEXT("Gaze Z"));
		Pitch = FMath::Max(-8.f, Pitch - 6.f * Gesture->Pulse(17, 35, 40, 55));
		// A short, open gasp under the blink, then relax into the held bashful pose.
		float& Jaw = Weights.FindOrAdd(TEXT("jawOpen"));
		Jaw = FMath::Lerp(Jaw, .36f, Gesture->Pulse(69, 73, 76, 88));
		for (FName Name : {FName(TEXT("mouthFrownLeft")), FName(TEXT("mouthFrownRight")), FName(TEXT("mouthFunnel"))})
			Weights.FindOrAdd(Name) *= 1.f - .75f * Flinch;
	}
	if (Motion && Motion->Weight() > 0.f) Flinch = FMath::Max(Flinch, StageFace(Weights, *Motion));
	// Speech never enters Current, so advancing mid-syllable cannot leak into the next pose.
	if (Clip) Speak(Weights, *Clip, *Playback);
	UpdateTeeth(Mesh, Weights);
	Evaluate(Weights, FMath::Max(Blink, Flinch));
	for (const auto& Pair : Applied)
	{
		if (!Weights.Contains(Pair.Key)) Mesh.SetMorphTarget(Pair.Key, 0.f);
	}
	for (const auto& Pair : Weights)
	{
		if (Pair.Value != Applied.FindRef(Pair.Key)) Mesh.SetMorphTarget(Pair.Key, Pair.Value);
	}
	Applied = MoveTemp(Weights);
}

void FFixHimFace::Stop(USkeletalMeshComponent& Mesh)
{
	for (const auto& Pair : Applied) Mesh.SetMorphTarget(Pair.Key, 0.f);
	ActiveKey.Reset();
	NextBeat = 0;
	Applied.Reset();
	Target.Reset();
	Next.Reset();
	SetBlush(0.f, 0.f);
	TickBlush(Mesh, 0.f);
	UpdateTeeth(Mesh, Applied);
	Current.Reset();
	From.Reset();
	Line = INDEX_NONE;
}
