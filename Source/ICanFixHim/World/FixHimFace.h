// I Can Fix Him - AI Game Jam 2026
#pragma once

#include "CoreMinimal.h"

class USkeletalMeshComponent;
struct FDialogueView;
struct FGlassesGesture;
struct FEncounterGesture;
class FJsonObject;
struct FHunkDefinition;

/** A dialogue performance layered over skeletal idle playback. Only owns the face channels. */
class FFixHimFace
{
public:
	bool Load(const FHunkDefinition& Def, const USkeletalMeshComponent& Mesh);
	void BeginArrival(USkeletalMeshComponent& Mesh, const FEncounterGesture& Motion);
	void Show(const FDialogueView& View);
	void SetBlush(float Amount, float Seconds);
	void Tick(USkeletalMeshComponent& Mesh, float DeltaSeconds, TOptional<FVector> Camera = {}, const FGlassesGesture* Gesture = nullptr,
		TOptional<float> Playback = {}, const FEncounterGesture* Motion = nullptr);
	const FString& VoiceKey() const { return ActiveKey; }
	void Stop(USkeletalMeshComponent& Mesh);

private:
	friend class FFixHimFaceTest;
	using FPose = TMap<FName, float>;
	struct FBlushKey
	{
		float Frame, Amount;
	};
	int32 FaceSlot = INDEX_NONE;
	float Blush = 0.f, BlushFrom = 0.f, BlushFrame = 0.f;
	TArray<FBlushKey> Warmth;
	void LoadBlush(const FJsonObject& Root);
	void TickBlush(USkeletalMeshComponent& Mesh, float Seconds);
	float StageFace(FPose& Weights, const FEncounterGesture& Motion) const;

	struct FCue
	{
		FString Start;
		FString Hold;
		TArray<FBlushKey> Blush;
	};
	struct FBeat
	{
		float Start, Blend;
		FString Pose;
	};
	struct FSpeech
	{
		float Seconds;
		TArray<uint8> Mouth;
		TArray<FBeat> Beats;
	};
	TMap<FString, FSpeech> Speech;
	FString ActiveKey;
	int32 NextBeat = 0;
	void LoadSpeech(const FString& Id, const USkeletalMeshComponent& Mesh);
	static void Speak(FPose& Weights, const FSpeech& Track, float Time);
	int32 TrimSlot = INDEX_NONE;
	void UpdateTeeth(USkeletalMeshComponent& Mesh, const FPose& Weights) const;
	TMap<FString, FPose> Poses;
	TMap<FString, TArray<FCue>> Cues;
	FPose From, Current, Applied;
	FTransform ReferenceHead;
	FVector EyeCenter = FVector::ZeroVector;
	int32 HeadIndex = INDEX_NONE;
	int32 FingerIndex = INDEX_NONE;
	FVector LocalPad = FVector::ZeroVector;
	void InspectFinger(const USkeletalMeshComponent& Mesh, const FGlassesGesture& Gesture, FPose& Weights) const;
	bool bReturning = false;
	FVector2D GazeAngles(const USkeletalMeshComponent& Mesh, const FVector& Point) const;
	FString Target, Next, Node;
	int32 Line = INDEX_NONE;
	float Elapsed = 0.f, Duration = 0.f, BlinkTime = 0.f;
	void BlendTo(const FString& Name, float Seconds);
	static void Evaluate(FPose& Weights, float Blink);
};
