// I Can Fix Him - AI Game Jam 2026
#include "World/FixHimGesture.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "Audio/FixHimSfxSubsystem.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dialogue/DialogueTypes.h"
#include "Dialogue/FixHimVoiceSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "World/FixHimPuffFx.h"

namespace
{
	// A cancelled gesture releases the props first, then the arm follows.
	constexpr float ArmRelease = .8f;
	constexpr float EffectRelease = .42f;

	float ClipEnd(bool bQuiet) { return bQuiet ? 111.f : 153.f; }

	float ClipWeight(float Frame, bool bQuiet)
	{
		return FMath::SmoothStep(0.f, bQuiet ? 16.f : 11.f, Frame) -
			FMath::SmoothStep(bQuiet ? 92.f : 129.f, ClipEnd(bQuiet), Frame);
	}

	// Only the game thread reads dialogue state. The worker gets an immutable snapshot.
	struct FDialoguePoseProxy final : FAnimInstanceProxy
	{
		explicit FDialoguePoseProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}
		UAnimSequence* Idle = nullptr;
		UAnimSequence* Push = nullptr;
		UAnimSequence* Clip = nullptr;
		float ClipTime = 0.f, ClipWeight = 0.f;
		TArray<FDialogueActing::FJoint> Acting;
		float IdleTime = 0.f, Time = 0.f, Weight = 0.f;

		virtual void PreUpdate(UAnimInstance* Instance, float Seconds) override
		{
			FAnimInstanceProxy::PreUpdate(Instance, Seconds);
			const auto* Body = CastChecked<UFixHimGesture>(Instance);
			Idle = Body->Idle;
			Acting = Body->Acting.Snapshot();
			Push = Body->State.bQuiet ? Body->QuietPush : Body->Push;
			IdleTime = Body->IdleTime;
			Time = Body->State.BodyFrame() / 30.f;
			Weight = Body->State.BodyWeight();
			Clip = Body->ActiveClip();
			ClipWeight = Body->Encounter.Weight();
			ClipTime = FMath::Max(0.f, Body->Encounter.Frame) / 30.f;
		}

		virtual bool Evaluate(FPoseContext& Output) override
		{
			Output.ResetToRefPose();
			if (!Idle) return true;
			FAnimationPoseData Base(Output);
			Idle->GetAnimationPose(Base, FAnimExtractContext(double(IdleTime)));
			// Apply the body before the absolute contact clip so its IK stays exact.
			const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
			for (const auto& Joint : Acting)
			{
				const auto Index = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Joint.MeshIndex));
				if (Index.IsValid())
				{
					FTransform& Bone = Output.Pose[Index];
					Bone.SetRotation(Joint.Apply(Bone.GetRotation()));
				}
			}
			auto Blend = [&](UAnimSequence* Sequence, float Seconds, float Alpha)
			{
				if (!Sequence || Alpha <= 0.f) return;
				FPoseContext Gesture(Output);
				Gesture.ResetToRefPose();
				FAnimationPoseData Layer(Gesture);
				Sequence->GetAnimationPose(Layer, FAnimExtractContext(double(Seconds)));
				FAnimationRuntime::BlendTwoPosesTogetherInPlace(Base, Layer, 1.f - Alpha);
			};
			Blend(Push, Time, Weight);
			Blend(Clip, ClipTime, ClipWeight);
			return true;
		}
	};
}

FAnimInstanceProxy* UFixHimGesture::CreateAnimInstanceProxy()
{
	return new FDialoguePoseProxy(this);
}

void FGlassesGesture::Show(const FDialogueView& View)
{
	if (Node == View.NodeId && Line == View.LineIndex && !View.bIsReturn) return;
	// A reader can advance into the spoken follow-up while he studies his hand.
	// Earlier advances cancel the approach. A second advance always releases it.
	const bool bFinishInspection = bQuiet && bPlaying && Frame >= 42.f && !View.bIsReturn
		&& View.NodeId == Node && View.LineIndex == Line + 1 && View.Gesture.IsNone()
		&& View.Speaker == EDialogueSpeaker::Hunk;
	Node = View.NodeId;
	Line = View.LineIndex;
	if (bFinishInspection) return;
	const bool bQuietCue = View.Gesture == TEXT("QuietPush");
	if (!View.bIsReturn && (bQuietCue || View.Gesture == TEXT("PushGlasses")))
	{
		bQuiet = bQuietCue;
		Frame = Weight = Release = 0.f;
		bPlaying = true;
	}
	else if (bPlaying)
	{
		// Stop the effect clock here. Only the body can continue along the reach.
		bPlaying = false;
		ReleaseFrom = Weight;
		Release = ArmRelease;
	}
}

float FGlassesGesture::Pulse(float Start, float Peak, float Hold, float End) const
{
	return Weight * (FMath::SmoothStep(Start, Peak, Frame) - FMath::SmoothStep(Hold, End, Frame));
}

float FGlassesGesture::Slip() const
{
	return bQuiet ? .65f * Pulse(1, 15, 31, 42) : Pulse(10, 28, 57, 69);
}

float FGlassesGesture::BodyFrame() const
{
	if (Release <= 0.f) return Frame;
	// Slow from playback speed to rest over eight frames. Limit the travel
	// near the start and contact so a skip cannot start a recoil or inspection.
	const float Contact = bQuiet ? 42.f : 69.f;
	const float Limit = Frame < Contact ? Contact : ClipEnd(bQuiet);
	const float Distance = FMath::Min3(4.f, Frame, Limit - Frame);
	if (Distance <= 0.f) return Frame;
	const float Elapsed = (ArmRelease - Release) * 30.f;
	const float T = FMath::Clamp(Elapsed / (2.f * Distance), 0.f, 1.f);
	return Frame + Distance * T * (2.f - T);
}

float FGlassesGesture::BodyWeight() const
{
	// During an interrupted blend-in the influence is still changing, too.
	if (Release <= 0.f) return Weight;
	return ClipWeight(BodyFrame(), bQuiet) * FMath::SmoothStep(0.f, ArmRelease, Release);
}

bool FGlassesGesture::Advance(float Seconds)
{
	if (!bPlaying)
	{
		if (Release > 0.f)
		{
			Release = FMath::Max(0.f, Release - Seconds);
			Weight = ReleaseFrom * FMath::SmoothStep(ArmRelease - EffectRelease, ArmRelease, Release);
		}
		return false;
	}
	const float Before = Frame;
	Frame += Seconds * 30.f;
	Weight = ClipWeight(Frame, bQuiet);
	bPlaying = Frame < ClipEnd(bQuiet);
	return !bQuiet && Before < 69.f && Frame >= 69.f;
}

void FGlassesGesture::ApplyCurlPose(USkeletalMeshComponent& Mesh) const
{
	// Two joints per lock, sampled by wyatt_static.py. Evaluate the arc corrections
	// after fading the rotations so an interrupted curl follows the same path home.
	// Hold through finger contact, kick at the bridge spark, then settle once.
	// Match charge() in wyatt_gesture.py.
	const float Root = bQuiet ? 0.f : .84f * Pulse(1, 8, 76, 106) + .16f * Pulse(69, 73, 76, 106);
	const float Tip = bQuiet ? 0.f : .82f * Pulse(3, 11, 78, 101) + .18f * Pulse(70, 75, 78, 101);
	Mesh.SetMorphTarget(TEXT("StaticLift"), Root);
	Mesh.SetMorphTarget(TEXT("StaticFrizz"), Tip);
	Mesh.SetMorphTarget(TEXT("StaticRootArc"), 4.f * Root * (1.f - Root));
	Mesh.SetMorphTarget(TEXT("StaticTipArc"), 4.f * Tip * (1.f - Tip));
	// The equivalent product basis inverted the strand cross sections in the
	// isolated corrective, so FBX exported reversed normals into the blend.
	Mesh.SetMorphTarget(TEXT("StaticCoupling"), Root + Tip - Root * Tip);

	// Share the current hair material during the effect, including its reveal.
	// Clearing the override restores the invisible default on every LOD.
	const int32 Slot = Mesh.GetMaterialIndex(FlyawaySlot);
	if (Slot != INDEX_NONE)
	{
		const int32 Hair = Mesh.GetMaterialIndex(TEXT("Wyatt_Hair"));
		const bool bCharged = FMath::Max(Root, Tip) > .01f && Hair != INDEX_NONE;
		UMaterialInterface* Material = bCharged ? Mesh.GetMaterial(Hair) : nullptr;
		Mesh.SetMaterial(Slot, Material);
	}
}

void FEncounterGesture::Start(EClip Which, float Delay)
{
	Clip = Which;
	Frame = -Delay;
	Release = -1.f;
}

void FEncounterGesture::Advance(float Seconds)
{
	if (Clip == EClip::None) return;
	Frame += Seconds * 30.f;
	if (Release > 0.f) Release = FMath::Max(0.f, Release - Seconds * 30.f);
	if (Clip == EClip::Sleeve && (Frame >= 92.f || Release == 0.f))
		*this = {};
}

float FEncounterGesture::Weight() const
{
	switch (Clip)
	{
	case EClip::Arrive:
		return 1.f - FMath::SmoothStep(48.f, End, Frame);
	case EClip::Sleeve:
		return FMath::SmoothStep(0.f, 9.f, Frame) * (1.f - FMath::SmoothStep(75.f, 92.f, Frame))
			* (Release >= 0.f ? FMath::SmoothStep(0.f, Fade, Release) : 1.f);
	case EClip::Depart:
	case EClip::Farewell:
		return FMath::SmoothStep(0.f, 16.f, Frame);
	default:
		return 0.f;
	}
}

UAnimSequence* UFixHimGesture::ActiveClip() const
{
	switch (Encounter.Clip)
	{
	case FEncounterGesture::EClip::Arrive: return Arrive;
	case FEncounterGesture::EClip::Sleeve: return Sleeve;
	case FEncounterGesture::EClip::Depart: return Depart;
	case FEncounterGesture::EClip::Farewell: return Farewell;
	default: return nullptr;
	}
}

void UFixHimGesture::Step(USkeletalMeshComponent& Mesh, float Seconds)
{
	if (!Idle || !Push) return;
	const float Previous = Encounter.Frame;
	Encounter.Advance(Seconds);
	auto Crossed = [&](float Mark) { return Previous < Mark && Encounter.Frame >= Mark && Encounter.Frame < Mark + 6.f; };
	using EClip = FEncounterGesture::EClip;
	if (Encounter.Clip == EClip::Arrive && Crossed(19.f))
		FixHim::SfxAt(&Mesh, TEXT("Thud"), Mesh.GetComponentLocation(), .45f, .03f);
	if (Encounter.Clip == EClip::Sleeve && Encounter.Release < 0.f && Crossed(49.f))
		FixHim::SfxAt(&Mesh, TEXT("Sizzle"), Mesh.GetSocketLocation(TEXT("lowerarm_l")), .32f, .04f);
	IdleTime = FMath::Fmod(IdleTime + Seconds, Idle->GetPlayLength());
	const auto* Voice = Acting.VoiceKey().IsEmpty() ? nullptr : UFixHimVoiceSubsystem::Get(GetWorld());
	const bool bTouch = Acting.Advance(Seconds, Voice ? Voice->PlaybackSeconds(Acting.VoiceKey()) : TOptional<float>());
	if (bTouch && !bWiringQuiet && !Encounter.Leaving())
	{
		AFixHimPuffFx::SpawnFingerSpark(Mesh, SparkArc);
	}
	if (State.bQuiet && !QuietPush)
	{
		Stop(Mesh);
		return;
	}
	const bool bWasActive = State.Weight > 0.f;
	const bool bContact = State.Advance(Seconds);
	if (!bWasActive && State.Weight == 0.f) return;
	Mesh.SetMorphTarget(TEXT("GlassesSlip"), State.Slip());
	State.ApplyCurlPose(Mesh);
	if (bContact && !bWiringQuiet && !Encounter.Leaving())
	{
		AFixHimPuffFx::SpawnBridgeSpark(Mesh);
		if (auto* Sfx = GetWorld()->GetGameInstance()->GetSubsystem<UFixHimSfxSubsystem>())
			Sfx->Play2D(TEXT("Zap"), 1.f, 0.f);
	}
}

void UFixHimGesture::Stop(USkeletalMeshComponent& Mesh)
{
	State = {};
	Encounter = {};
	bPlayedSleeve = false;
	Acting.Reset();
	Mesh.SetMorphTarget(TEXT("GlassesSlip"), 0.f);
	State.ApplyCurlPose(Mesh);
}
