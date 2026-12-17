// I Can Fix Him - AI Game Jam 2026
#pragma once

#include "CoreMinimal.h"

class USkeletalMeshComponent;
struct FHunkDefinition;
struct FDialogueView;

/** Local rotations over the live dialogue idle. No root, face or prop channels. */
struct FDialogueActing
{
	struct FJoint
	{
		int32 MeshIndex;
		FQuat Offset = FQuat::Identity;
		FQuat Reference = FQuat::Identity;
		float Pin = 0.f;

		FQuat Apply(const FQuat& Idle) const
		{
			return (Offset * FQuat::Slerp(Idle, Reference, Pin)).GetNormalized();
		}
	};

	bool Load(const FHunkDefinition& Def, const USkeletalMeshComponent& Mesh);
	void Show(const FDialogueView& View);
	/** True only on the approach to a new pair of touching fingers. */
	bool Advance(float Seconds, TOptional<float> Playback);
	bool HasFingerContact() const { return ContactAt >= 0.f && Frame >= ContactAt; }
	void Reset();

	const TArray<FJoint>& Snapshot() const { return Current; }
	const FString& VoiceKey() const { return Voice; }
	FVector GazeTarget(const USkeletalMeshComponent& Mesh, const FVector& Camera, float Contact = 0.f) const;

private:
	struct FKey
	{
		float Frame;
		int32 Pose;
		float Amount;
	};
	struct FTarget
	{
		int32 Bone = INDEX_NONE;
		FVector Point = FVector::ZeroVector;
	};
	struct FLook
	{
		float Frame;
		int32 Target;
	};
	struct FTrack
	{
		TArray<FKey> Body;
		TArray<FLook> Looks;
	};
	struct FTiming
	{
		float Delay;
		float Pin;
		float Side;
	};
	using FPose = TArray<FQuat>;
	TArray<FPose> Poses;
	TArray<float> RightLead;
	TArray<float> PoseLock;
	TArray<int32> Guide;
	TMap<FString, TMap<int32, FTrack>> Cues;
	TArray<FJoint> Current;
	TArray<FTiming> Timing;
	TArray<int32> ArmLinks;
	TArray<FTarget> Targets;
	TArray<float> Focus, StartFocus;
	FPose From, Carry;
	FTrack Track;
	FString Node, Voice;
	int32 Line = INDEX_NONE;
	int32 Rest = INDEX_NONE;
	int32 Fidget = INDEX_NONE;
	float ContactAt = -1.f;
	int32 Head = INDEX_NONE;
	int32 FromGuide = INDEX_NONE, CurrentGuide = INDEX_NONE;
	float FromGuideWeight = 1.f, GuideWeight = 1.f;
	float Frame = 0.f;
	float CarryFrame = 0.f;
	float CarryDuration = 6.f;
	float Follow = 0.f;
	float Lock = 0.f, StartLock = 0.f;

	FQuat SampleJoint(int32 I, float Time, float CarryTime) const;
	void SampleBody();
	void SampleLook();
};
