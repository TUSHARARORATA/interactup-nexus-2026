import type { Metadata } from "next";
import ChallengeClient from "./ChallengeClient";

export const metadata: Metadata = {
  title: "30-second speaker challenge | InteractUp Nexus",
  description: "Speak for 30 seconds on a random topic and get tips on your pace and filler words.",
};

export default function ChallengePage() {
  return (
    <div className="page">
      <ChallengeClient />
    </div>
  );
}
