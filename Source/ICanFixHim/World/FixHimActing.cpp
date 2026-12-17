// I Can Fix Him - AI Game Jam 2026
#include "World/FixHimActing.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dialogue/DialogueTypes.h"
#include "Dialogue/FixHimVoiceSubsystem.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	using FJsonRow = TArray<TSharedPtr<FJsonValue>>;

	// The glasses clips own the entire pose. Other sequences can have
	// a lead-in (the kiss) or a landing (the tucked-in sleeve check).
	bool Exclusive(FName Gesture)
	{
		return Gesture == TEXT("PushGlasses") || Gesture == TEXT("QuietPush");
	}

	bool ReadRotations(const FJsonRow& Values, int32 Count, TArray<FQuat>& Out)
	{
		if (Values.Num() != 4 * Count) return false;
		Out.Reserve(Count);
		for (int32 I = 0; I < Values.Num(); I += 4)
		{
			double Q[4];
			for (int32 J = 0; J < 4; ++J)
				if (!Values[I + J]->TryGetNumber(Q[J])) return false;
			const FQuat Rot(Q[0], Q[1], Q[2], Q[3]);
			if (Rot.ContainsNaN() || !Rot.IsNormalized()) return false;
			Out.Add(Rot.GetNormalized());
		}
		return true;
	}
}

bool FDialogueActing::Load(const FHunkDefinition& Def, const USkeletalMeshComponent& Mesh)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("ICanFixHim/Data/Gestures") / (Def.Id + TEXT(".json"));
	FString Text;
	TSharedPtr<FJsonObject> Root;
	const FJsonRow *Bones, *Reference, *Rests;
	const TSharedPtr<FJsonObject> *Library, *Lines, *Leads, *Via, *Points, *Looks;
	if (!FFileHelper::LoadFileToString(Text, *Path) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root ||
		!Root->TryGetArrayField(TEXT("bones"), Bones) || Bones->IsEmpty() ||
		!Root->TryGetArrayField(TEXT("reference"), Reference) ||
		!Root->TryGetArrayField(TEXT("rests"), Rests) ||
		!Root->TryGetObjectField(TEXT("poses"), Library) || !Root->TryGetObjectField(TEXT("lines"), Lines) ||
		!Root->TryGetObjectField(TEXT("leads"), Leads) || !Root->TryGetObjectField(TEXT("via"), Via) ||
		!Root->TryGetObjectField(TEXT("targets"), Points) || !Root->TryGetObjectField(TEXT("looks"), Looks)) return false;

	FDialogueActing New;
	FPose Base;
	New.Head = Mesh.GetBoneIndex(TEXT("head"));
	if (New.Head == INDEX_NONE || !ReadRotations(*Reference, Bones->Num(), Base)) return false;
	for (const auto& Bone : *Bones)
	{
		FString Name;
		if (!Bone->TryGetString(Name)) return false;
		const FName BoneName(*Name);
		const int32 Index = Mesh.GetBoneIndex(BoneName);
		if (Index == INDEX_NONE || Mesh.BoneIsChildOf(BoneName, TEXT("head")) ||
			(BoneName != TEXT("spine_01") && !Mesh.BoneIsChildOf(BoneName, TEXT("spine_01"))) ||
			New.Current.ContainsByPredicate([Index](const FJoint& Joint){ return Joint.MeshIndex == Index; })) return false;

		// Each link samples slightly later than its parent. Delay the entire path
		// so the fingers can finish one movement as the shoulders start the next.
		const bool bArm = Name.EndsWith(TEXT("_l")) || Name.EndsWith(TEXT("_r"));
		const bool bDigit = Name.StartsWith(TEXT("thumb_")) || Name.StartsWith(TEXT("index_")) ||
			Name.StartsWith(TEXT("middle_")) || Name.StartsWith(TEXT("ring_")) || Name.StartsWith(TEXT("pinky_"));
		const float Lag = bDigit ? 4.2f :
			Name.StartsWith(TEXT("hand_")) ? 3.2f :
			Name.StartsWith(TEXT("lowerarm_")) ? 2.3f :
			Name.StartsWith(TEXT("upperarm_")) ? 1.2f :
			bArm ? .5f : Name.StartsWith(TEXT("spine_")) ? 0.f : .9f;
		const float Pin = bArm ? 1.f : Name.StartsWith(TEXT("spine_")) ? 0.f : .48f;
		const float Side = !bArm ? 0.f : Name.EndsWith(TEXT("_l")) ? -1.f : 1.f;
		if (Name == TEXT("upperarm_r") || Name == TEXT("upperarm_l") ||
			Name == TEXT("lowerarm_r") || Name == TEXT("lowerarm_l"))
			New.ArmLinks.Add(New.Current.Num());
		New.Timing.Add({Lag + (Side < 0.f ? .8f : 0.f), Pin, Side});
		New.Current.Add({Index, FQuat::Identity, Base[New.Current.Num()]});
	}
	TMap<FString, int32> Names;
	for (const auto& Pair : (*Library)->Values)
	{
		const FJsonRow* Values;
		const FString PoseName(*Pair.Key);
		FPose Pose;
		if (Names.Contains(PoseName) || !Pair.Value->TryGetArray(Values) ||
			!ReadRotations(*Values, Bones->Num(), Pose)) return false;
		Names.Add(PoseName, New.Poses.Add(MoveTemp(Pose)));
	}
	if (!Names.Contains(TEXT("Rest"))) return false;
	New.Rest = Names[TEXT("Rest")];
	if (const int32* Id = Names.Find(TEXT("Fidget"))) New.Fidget = *Id;
	// Pin contacts to the sampled idle. Between gestures, let the live idle
	// move the collar, elbows and fingers under the authored stance.
	New.PoseLock.Init(1.f, New.Poses.Num());
	for (const auto& Value : *Rests)
	{
		FString Name;
		if (!Value->TryGetString(Name)) return false;
		const int32* Id = Names.Find(Name);
		if (!Id || New.PoseLock[*Id] != 1.f) return false;
		New.PoseLock[*Id] = .28f;
	}
	if (New.PoseLock[New.Rest] == 1.f) return false;
	New.RightLead.Init(0.f, New.Poses.Num());
	for (const auto& Pair : (*Leads)->Values)
	{
		const int32* Id = Names.Find(FString(Pair.Key));
		double Lead;
		if (!Id || !Pair.Value->TryGetNumber(Lead) || !FMath::IsFinite(Lead) || FMath::Abs(Lead) > .2)
			return false;
		New.RightLead[*Id] = float(Lead);
	}

	New.Guide.Init(INDEX_NONE, New.Poses.Num());
	for (const auto& Pair : (*Via)->Values)
	{
		const int32* Id = Names.Find(FString(Pair.Key));
		FString Route;
		if (!Id || !Pair.Value->TryGetString(Route) || !Names.Contains(Route)) return false;
		New.Guide[*Id] = Names[Route];
	}

	// A target can follow a finger or designate a fixed point in mesh space.
	TMap<FString, int32> TargetIds;
	TargetIds.Add(TEXT("Player"), New.Targets.AddDefaulted());
	for (const auto& Pair : (*Points)->Values)
	{
		FTarget Target;
		const FJsonRow* XYZ;
		FString Joint;
		if (Pair.Value->TryGetArray(XYZ))
		{
			if (XYZ->Num() != 3 || !(*XYZ)[0]->TryGetNumber(Target.Point.X) ||
				!(*XYZ)[1]->TryGetNumber(Target.Point.Y) || !(*XYZ)[2]->TryGetNumber(Target.Point.Z) ||
				Target.Point.ContainsNaN()) return false;
		}
		else if (Pair.Value->TryGetString(Joint))
		{
			Target.Bone = Mesh.GetBoneIndex(FName(*Joint));
			if (Target.Bone == INDEX_NONE) return false;
		}
		else return false;
		const FString Name(*Pair.Key);
		if (TargetIds.Contains(Name)) return false;
		TargetIds.Add(Name, New.Targets.Add(Target));
	}
	New.Focus.Init(0.f, New.Targets.Num());
	New.Focus[0] = 1.f;

	for (const auto* Section : {Lines, Looks})
	{
		const bool bBody = Section == Lines;
		for (const auto& Pair : (*Section)->Values)
		{
			const FString NodeId(*Pair.Key);
			const FDialogueNode* Script = Def.FindNode(NodeId);
			const TSharedPtr<FJsonObject>* NodeTracks;
			if (!Script || !Pair.Value->TryGetObject(NodeTracks)) return false;
			for (const auto& Entry : (*NodeTracks)->Values)
			{
				int32 Number;
				const FJsonRow* Keys;
				if (!LexTryParseString(Number, *Entry.Key) || !Script->Lines.IsValidIndex(Number) ||
					Exclusive(Script->Lines[Number].Gesture) || !Entry.Value->TryGetArray(Keys) || Keys->IsEmpty()) return false;
				auto& Cue = New.Cues.FindOrAdd(NodeId).FindOrAdd(Number);
				// Body tracks are loaded first. A glance must belong to an existing track.
				if (!Cue.Looks.IsEmpty() || (bBody ? !Cue.Body.IsEmpty() : Cue.Body.IsEmpty())) return false;
				double Last = 0.;
				for (const auto& Key : *Keys)
				{
					const FJsonRow* Values;
					FString Name;
					double At;
					if (!Key->TryGetArray(Values) || Values->Num() != (bBody ? 3 : 2) ||
						!(*Values)[0]->TryGetNumber(At) || !FMath::IsFinite(At) || At <= Last ||
						!(*Values)[1]->TryGetString(Name)) return false;
					Last = At;
					if (bBody)
					{
						double Amount;
						if (!Names.Contains(Name) || !(*Values)[2]->TryGetNumber(Amount) ||
							!FMath::IsFinite(Amount) || Amount < 0. || Amount > 1.) return false;
						Cue.Body.Add({float(At), Names[Name], float(Amount)});
					}
					else
					{
						if (!TargetIds.Contains(Name)) return false;
						Cue.Looks.Add({float(At), TargetIds[Name]});
					}
				}
			}
		}
	}
	New.Reset();
	*this = MoveTemp(New);
	return true;
}

void FDialogueActing::Show(const FDialogueView& View)
{
	if (Current.IsEmpty() || (Line == View.LineIndex && Node == View.NodeId && !View.bIsReturn)) return;
	Line = View.LineIndex;
	Node = View.NodeId;
	Voice.Reset();
	const auto* Scene = Cues.Find(Node);
	const auto* Keys = Scene ? Scene->Find(Line) : nullptr;
	// A silent hold can arrive while the arm is still rising. If both the
	// posture and gaze are already on their way there, finish that motion on
	// its original timing. Restarting the approach would brake the wrist.
	if (Keys && !View.bIsReturn && View.Gesture.IsNone() && View.Speaker != EDialogueSpeaker::Hunk &&
		Keys->Body.Num() == 1 && Keys->Looks.Num() <= 1 && !Track.Body.IsEmpty())
	{
		const FKey& Hold = Keys->Body[0];
		const FKey& Landing = Track.Body.Last();
		const int32 Aim = Keys->Looks.IsEmpty() ? 0 : Keys->Looks[0].Target;
		const bool bSameGaze = Track.Looks.IsEmpty() ? Focus[Aim] >= 1.f :
			Track.Looks.Num() == 1 && Track.Looks[0].Target == Aim;
		if (bSameGaze && Landing.Pose == Hold.Pose && Landing.Amount == Hold.Amount &&
			Landing.Frame - Frame <= Hold.Frame) return;
	}

	// Follow the outgoing path rather than extrapolating through a grip.
	// If both lines are settling into a rest, carry more of the descent.
	// Otherwise the wrists would brake and fall a second time mid-release.
	float Window = 2.f;
	if (Frame > 0.f && Keys && !View.bIsReturn && PoseLock[Keys->Body[0].Pose] < 1.f)
	{
		for (const FKey& Key : Track.Body)
		{
			if (Key.Frame < Frame) continue;
			if (PoseLock[Key.Pose] < 1.f)
				Window = FMath::Clamp(Key.Frame - Frame, 2.f, 6.f);
			break;
		}
	}
	for (int32 I = 0; I < Current.Num(); ++I)
	{
		const FQuat Now = Current[I].Offset;
		if (Track.Body.IsEmpty())
			Carry[I] = FQuat::Identity;
		else if (CarryFrame > 0.f)
		{
			// A second click before the voice starts can only continue the
			// previous release. Never start the skipped gesture.
			const float Ahead = Frame > 0.f ? Frame + Window : 0.f;
			Carry[I] = (Now.Inverse() * SampleJoint(I, Ahead, CarryFrame + Window)).GetNormalized();
		}
		From[I] = Now;
	}
	Frame = CarryFrame = 0.f;
	// A cubic ease-out has an initial slope of three.
	CarryDuration = 3.f * Window;
	StartFocus = Focus;
	StartLock = Lock;
	FromGuide = CurrentGuide;
	FromGuideWeight = GuideWeight;
	Track.Body.Reset();
	Track.Looks.Reset();
	if (Exclusive(View.Gesture))
	{
		// The absolute clip takes priority. Prepare the same relaxed arms
		// underneath it, so its fade-out does not produce another gesture.
		Track.Body.Add({30.f, Rest, 1.f});
	}
	else if (!Keys)
	{
		Track.Body.Add({33.f, Rest, 1.f});
	}
	else if (View.bIsReturn)
	{
		// Restore the held posture without replaying a startle or a glance.
		Track.Body.Add({29.f, Keys->Body.Last().Pose, Keys->Body.Last().Amount});
		if (!Keys->Looks.IsEmpty()) Track.Looks.Add({6.f, Keys->Looks.Last().Target});
	}
	else
	{
		Track = *Keys;
		if (View.Speaker == EDialogueSpeaker::Hunk)
			Voice = UFixHimVoiceSubsystem::MakeKey(View.HunkId, Node, Line);
	}
	// A skipped preparation can leave the wrist at the hip instead of near
	// the chest. Allow more time for that longer path into a fast reaction.
	FKey& First = Track.Body[0];
	if (First.Frame < 18.f)
	{
		const float Limit = Track.Body.Num() > 1 ? FMath::Min(18.f, Track.Body[1].Frame - 4.f) : 18.f;
		for (int32 I : ArmLinks)
		{
			const FQuat Target = FQuat::Slerp(Poses[Rest][I], Poses[First.Pose][I], First.Amount);
			const float Degrees = FMath::RadiansToDegrees(From[I].AngularDistance(Target));
			First.Frame = FMath::Max(First.Frame, FMath::Min(Limit, Degrees / 4.5f));
		}
	}
	// Arm the first approach only. The hold and the subsequent fingertip
	// roll are part of the same contact, even across two lines.
	ContactAt = -1.f;
	if (!View.bIsReturn)
	{
		for (const auto& Key : Track.Body)
		{
			if (Key.Pose != Fidget || Key.Amount < .95f) continue;
			ContactAt = FMath::Max(1.f, Key.Frame - 6.f);
			break;
		}
	}
	// Compress the overlap on quick reactions, including the warning palm.
	Follow = FMath::Min(1.f, Track.Body[0].Frame / 24.f);
	if (Track.Looks.IsEmpty() || Track.Looks[0].Frame > 12.f)
		Track.Looks.Insert(FLook{6.f, 0}, 0);
}

FQuat FDialogueActing::SampleJoint(int32 I, float Time, float CarryTime) const
{
	const FTiming& Joint = Timing[I];
	const float At = Time - Joint.Delay * Follow;
	int32 Index = 0;
	while (Index + 1 < Track.Body.Num() && At >= Track.Body[Index].Frame) ++Index;
	const FKey& B = Track.Body[Index];
	const FKey* A = Index ? &Track.Body[Index - 1] : nullptr;
	const float Start = A ? A->Frame : 0.f;
	const float T = FMath::Clamp((At - Start) / (B.Frame - Start), 0.f, 1.f);
	const float Shift = Joint.Side * RightLead[B.Pose] * 4.f * T * (1.f - T);
	const float Progress = FMath::SmoothStep(0.f, 1.f, T + Shift);
	auto Sample = [&](const FKey& Key)
	{
		return FQuat::Slerp(Poses[Rest][I], Poses[Key.Pose][I], Key.Amount);
	};
	FQuat StartPose = A ? Sample(*A) : From[I];
	FQuat EndPose = Sample(B);
	if (!A && CarryTime > 0.f && !Carry[I].IsIdentity())
	{
		// Move the start of the new path along with the arm.
		const float Remaining = FMath::Max(0.f, 1.f - CarryTime / CarryDuration);
		const float ProgressAlongPath = 1.f - FMath::Cube(Remaining);
		StartPose = (StartPose * FQuat::Slerp(FQuat::Identity, Carry[I], ProgressAlongPath)).GetNormalized();
	}
	// Guide a crossing wrist past the opposite sleeve. A repeated grip
	// keeps contact instead of opening and closing between two keys.
	const int32 Outgoing = A ? Guide[A->Pose] : FromGuide;
	const int32 Incoming = Guide[B.Pose];
	if (Incoming != Outgoing && Joint.Side != 0.f)
	{
		const float Alpha = FMath::SmoothStep(0.f, 1.f, T);
		const float Arc = 4.f * Alpha * (1.f - Alpha) * (A ? 1.f : FromGuideWeight);
		if (Outgoing != INDEX_NONE) StartPose = FQuat::Slerp(StartPose, Poses[Outgoing][I], Arc);
		if (Incoming != INDEX_NONE) EndPose = FQuat::Slerp(EndPose, Poses[Incoming][I], Arc);
	}
	return FQuat::Slerp(StartPose, EndPose, Progress);
}

void FDialogueActing::SampleBody()
{
	if (Track.Body.IsEmpty()) return;
	// The shoulders lead the wrist by a few frames. Evaluate each link on its
	// own clock, including across a key, without shortening the travel time.
	const float BodyFrame = Frame - 2.5f * Follow;
	int32 Next = 0;
	while (Next + 1 < Track.Body.Num() && BodyFrame >= Track.Body[Next].Frame) ++Next;
	const FKey& To = Track.Body[Next];
	const FKey* Previous = Next ? &Track.Body[Next - 1] : nullptr;
	const float Weight = FMath::SmoothStep(Previous ? Previous->Frame : 0.f, To.Frame, BodyFrame);
	const int32 Leaving = Previous ? Guide[Previous->Pose] : FromGuide;
	const int32 Arriving = Guide[To.Pose];
	const float StartWeight = Previous ? 1.f : FromGuideWeight;
	CurrentGuide = Weight >= .5f ? Arriving : Leaving;
	// At the peak of the arc the wrist is already clear. Carry only the
	// unused guide influence through a click, so it cannot make a second
	// trip over the sleeve. (1 - 2w)^2 is the complement of 4w(1 - w).
	GuideWeight = Leaving == Arriving ? FMath::Lerp(StartWeight, 1.f, Weight) :
		FMath::Square(1.f - 2.f * Weight) * (Weight < .5f ? StartWeight : 1.f);
	Lock = Weight >= 1.f ? PoseLock[To.Pose] :
		FMath::Lerp(Previous ? PoseLock[Previous->Pose] : StartLock, PoseLock[To.Pose], Weight);

	for (int32 I = 0; I < Current.Num(); ++I)
	{
		Current[I].Offset = SampleJoint(I, Frame, CarryFrame);
		Current[I].Pin = Lock * Timing[I].Pin;
	}
	// The left fingertips are the last to settle (4.2 + 0.8 frames).
	if (Frame >= Track.Body.Last().Frame + 5.f * Follow) Track.Body.Reset();
}

void FDialogueActing::SampleLook()
{
	if (Track.Looks.IsEmpty()) return;
	int32 Next = 0;
	while (Next + 1 < Track.Looks.Num() && Frame >= Track.Looks[Next].Frame) ++Next;
	const FLook& B = Track.Looks[Next];
	const FLook* A = Next ? &Track.Looks[Next - 1] : nullptr;
	// A short saccade, followed by a hold. Don't scan slowly between marks.
	const float Start = FMath::Max(A ? A->Frame : 0.f, B.Frame - 5.f);
	const float Alpha = FMath::SmoothStep(Start, B.Frame, Frame);
	for (int32 I = 0; I < Focus.Num(); ++I)
	{
		const float Previous = A ? float(I == A->Target) : StartFocus[I];
		Focus[I] = FMath::Lerp(Previous, float(I == B.Target), Alpha);
	}
	if (Frame >= Track.Looks.Last().Frame) Track.Looks.Reset();
}

FVector FDialogueActing::GazeTarget(const USkeletalMeshComponent& Mesh, const FVector& Camera, float Contact) const
{
	if (Focus.IsEmpty() || Focus[0] >= 1.f || Contact >= 1.f) return Camera;
	// Blend directions, so a close fingertip has the same influence as the distant camera.
	const FVector Pivot = Mesh.GetBoneTransform(Head).GetLocation();
	FVector Direction = FVector::ZeroVector;
	double Distance = 0.;
	for (int32 I = 0; I < Focus.Num(); ++I)
	{
		// The glasses clip supplies its own glance. Match its fade on entry
		// and release so a skip cannot pop the eyes back to camera.
		const float Weight = FMath::Lerp(Focus[I], float(I == 0), Contact);
		if (Weight <= 0.f) continue;
		const FTarget& Target = Targets[I];
		const FVector Aim = I == 0 ? Camera : Target.Bone != INDEX_NONE ?
			Mesh.GetBoneTransform(Target.Bone).GetLocation() :
			Mesh.GetComponentTransform().TransformPosition(Target.Point);
		const FVector Ray = Aim - Pivot;
		Direction += Ray.GetSafeNormal() * Weight;
		Distance += Ray.Size() * Weight;
	}
	return Pivot + Direction.GetSafeNormal() * Distance;
}

bool FDialogueActing::Advance(float Seconds, TOptional<float> Playback)
{
	if (Track.Body.IsEmpty() && Track.Looks.IsEmpty()) return false;
	const bool bBefore = !HasFingerContact();
	const float Step = Seconds * 30.f;
	if (Playback.IsSet())
	{
		// Mixer callbacks advance in blocks. Following every block literally
		// alternates fast and slow frames even during an even arm sweep.
		const float Sound = *Playback * 30.f;
		const float Predicted = Frame + Step;
		const float Drift = Sound - Predicted;
		if (Frame == 0.f || Step <= 0.f || FMath::Abs(Drift) > 3.f)
			Frame = FMath::Max(Frame, Sound); // wait for onset, or resync after a hitch
		else
			Frame = FMath::Max(Frame, Predicted + Drift * (1.f - FMath::Exp(-Seconds * 5.f)));
	}
	else
	{
		Frame += Step;
	}
	// Only the incoming gesture waits for speech. The outgoing arm keeps
	// slowing down during the mixer startup, even if the audio clock is zero.
	CarryFrame = FMath::Max(Frame, CarryFrame + Step);
	SampleBody();
	SampleLook();
	if (Track.Body.IsEmpty() && Track.Looks.IsEmpty()) Voice.Reset();
	return bBefore && HasFingerContact() && Frame - ContactAt < 9.f;
}

void FDialogueActing::Reset()
{
	Voice.Reset();
	Line = INDEX_NONE;
	Frame = CarryFrame = Follow = 0.f;
	ContactAt = -1.f;
	CurrentGuide = FromGuide = INDEX_NONE;
	GuideWeight = FromGuideWeight = 1.f;
	Track.Body.Reset();
	Track.Looks.Reset();
	for (int32 I = 0; I < Focus.Num(); ++I) Focus[I] = float(I == 0);
	if (Rest == INDEX_NONE) return;
	// Match the stance at the ends of both absolute glasses clips.
	Lock = StartLock = PoseLock[Rest];
	From = Poses[Rest];
	Carry.Init(FQuat::Identity, Current.Num());
	for (int32 I = 0; I < Current.Num(); ++I)
	{
		Current[I].Offset = From[I];
		Current[I].Pin = Lock * Timing[I].Pin;
	}
}
