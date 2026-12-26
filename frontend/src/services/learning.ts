import Vue from "vue";
import { request } from "./api";
import { accountScope, assertScope } from "./courses";
import type { RequestOptions } from "./http";
import type { AvatarFrame } from "../types/domain";

export interface CheckIn {
  day: string;
  checkedIn: boolean;
  created: boolean;
  message: string | null;
  pointsEarned: number;
}

export interface AchievementBadge {
  id: string;
  name: string;
  description: string;
  progress: number;
  target: number;
  earned: boolean;
}

export interface Achievements {
  learningDays: number;
  checkInDays: number;
  completedTasks: number;
  pendingTasks: number;
  recentDays: Array<{ day: string; active: boolean; checkIn?: "normal" | "makeup" | null; canMakeUp?: boolean }>;
  badges?: AchievementBadge[];
}

export type ShopItem = {
  id: "makeup-card";
  kind: "card";
} | {
  id: AvatarFrame;
  kind: "frame";
};

export type RewardItem = ShopItem & { name: string; description: string; price: number; owned: boolean };

export interface Wallet {
  points: number;
  cards: number;
  tasksTowardCard: number;
  tasksPerCard: number;
  signPoints: number;
  taskPoints: number;
  avatarFrame: AvatarFrame | null;
  items: RewardItem[];
}

export type PostKind = "note" | "help";
export interface FeedDraft {
  kind: PostKind;
  title: string;
  body: string;
}
export interface FeedLike {
  liked: boolean;
  likeCount: number;
}
export interface FeedPost extends FeedDraft, FeedLike {
  id: string;
  author: string;
  avatarFrame: AvatarFrame | null;
  mine: boolean;
  createdAt: string;
}

export interface Buddy {
  id: string;
  userId: string;
  name: string;
  avatar?: string;
  avatarFrame?: AvatarFrame | null;
  status: "incoming" | "outgoing" | "accepted";
}

export interface BuddyMessage {
  id: string;
  mine: boolean;
  text: string;
  sentAt: string;
  unread?: boolean;
}

export interface BuddyUnread {
  count: number;
  items: Array<{ buddyId: string; name: string; count: number }>;
}

export interface BuddyMessages {
  items: BuddyMessage[];
  olderCursor: string | null;
}

export type RankingPeriod = "day" | "week" | "month";
export interface Ranking {
  start: string;
  end: string;
  items: Array<{
    rank: number;
    userId: string;
    name: string;
    mine: boolean;
    learningDays: number;
    completedTasks: number;
    attempts: number;
  }>;
}

export const learningEvents = new Vue();

async function scoped<T>(path: string, options?: RequestOptions) {
  const scope = accountScope();
  assertScope(scope);
  const result = await request<T>("/learning" + path, options);
  assertScope(scope);
  return result;
}

export const getCheckIn = () => scoped<CheckIn>("/check-in");
export const checkIn = () => scoped<CheckIn>("/check-in", { method: "POST" });
export const getAchievements = () => scoped<Achievements>("/achievements");
export const getWallet = () => scoped<Wallet>("/rewards");
export const redeemReward = (item: RewardItem["id"], requestId: string) =>
  scoped<Wallet>("/rewards/redeem", { method: "POST", body: { item, requestId } });
export const equipFrame = (frame: AvatarFrame | null) =>
  scoped<Wallet>("/rewards/frame", { method: "PATCH", body: { frame } });
export const makeUpCheckIn = (day: string) =>
  scoped<{ day: string; created: boolean; wallet: Wallet }>("/check-in/makeup", { method: "POST", body: { day } });
export const getStudyFeed = (before = "") =>
  scoped<{ items: FeedPost[]; nextCursor: string | null }>("/feed" + (before ? "?before=" + encodeURIComponent(before) : ""));
export const publishStudyPost = (draft: FeedDraft) => scoped<FeedPost>("/feed", { method: "POST", body: draft });
export const likeStudyPost = (id: string, liked: boolean) =>
  scoped<FeedLike>("/feed/" + encodeURIComponent(id) + "/like", { method: "PUT", body: { liked } });
export const deleteStudyPost = (id: string) => scoped<void>("/feed/" + encodeURIComponent(id), { method: "DELETE" });
export const getBuddies = () => scoped<{ code: string; items: Buddy[] }>("/buddies");
export const getBuddyUnread = () => scoped<BuddyUnread>("/buddies/unread");
export const inviteBuddy = (code: string) => scoped<Buddy>("/buddies", { method: "POST", body: { code } });
export const acceptBuddy = (id: string) => scoped<Buddy>("/buddies/" + encodeURIComponent(id), { method: "PATCH" });
export const removeBuddy = (id: string) => scoped<void>("/buddies/" + encodeURIComponent(id), { method: "DELETE" });
const messagesPath = (id: string) => "/buddies/" + encodeURIComponent(id) + "/messages";
export const getBuddyMessages = (id: string, before = "") =>
  scoped<BuddyMessages>(messagesPath(id) + (before ? "?before=" + encodeURIComponent(before) : ""));
export const sendBuddyMessage = (id: string, text: string) =>
  scoped<BuddyMessage>(messagesPath(id), { method: "POST", body: { text } });
export const readBuddyMessages = (id: string, messageId: string) =>
  scoped<void>("/buddies/" + encodeURIComponent(id) + "/read", { method: "PUT", body: { messageId } });
export const getRanking = (period: RankingPeriod) => scoped<Ranking>("/ranking?period=" + period);
