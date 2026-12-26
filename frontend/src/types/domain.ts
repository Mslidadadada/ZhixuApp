export interface Page<T> {
  items: T[];
  total: number;
}

export type AvatarFrame = "teal-orbit" | "gold-sunrise";

export interface Profile {
  name: string;
  major: string;
  grade: string;
  email: string;
  avatar: string;
  avatarFrame?: AvatarFrame | null;
  reducedMotion: boolean;
  reminders: boolean;
}

export interface Account {
  id: string;
  email: string;
  isGuest: boolean;
  emailVerified: boolean;
  profile: Profile;
}

export interface Course {
  id: string;
  name: string;
  teacher: string;
  description: string;
  chapter: string;
  lessons: number;
  completedLessons: number;
  progress: number;
  progressSource: string;
  cover: string;
  archived: boolean;
  sample: boolean;
  createdAt: string;
  materialCount?: number;
  _remote?: boolean;
}

export interface Material {
  id: string;
  courseId: string;
  name: string;
  type: string;
  size: string;
  sizeBytes: number;
  created: string;
  createdAt: string;
  sample: boolean;
  parseStatus: string;
  text?: string;
  url?: string;
  temporary?: boolean;
  _remote?: boolean;
}

export interface Subtask {
  id: string;
  title: string;
  done: boolean;
}

export interface Task {
  id: string;
  title: string;
  description: string;
  minutes: number;
  date: string;
  done: boolean;
  target: string;
  createdAt: string;
  kind: "exercise" | "custom";
  courseId: string | null;
  subtasks: Subtask[];
  questionIds: string[];
  completedQuestionIds: string[];
  reminderAt: string | null;
  completedAt: string | null;
  _remote?: boolean;
}

export interface Point {
  x: number;
  y: number;
}

export interface GraphNode extends Point {
  id: string;
  label: string;
  groupId?: string | null;
  status?: string;
  description?: string;
  reviewStatus?: string;
  taskId?: string | null;
  taskTitle?: string | null;
  taskDone?: boolean | null;
}

export interface GraphGroup {
  id: string;
  title: string;
  legacy?: boolean;
}

export interface GraphLink {
  source: string;
  target: string;
}

export type GraphEdge = [number, number];

export interface GraphParts {
  nodes: GraphNode[];
  groups?: GraphGroup[];
  links?: GraphLink[];
  edges?: GraphEdge[];
}

export interface CourseGraph extends GraphParts {
  courseId: string;
  id: string;
  course: Course;
  groups: GraphGroup[];
  links: GraphLink[];
  edges: GraphEdge[];
  title: string;
  goal: string;
  revision: number;
  configured: boolean;
  generationMode: "manual" | "legacy";
}

export interface SourceEvidence {
  materialId: string;
  name?: string;
  excerpt?: string;
  start?: number;
  end?: number;
  page?: number | null;
}

export interface Question {
  id: string;
  courseId: string;
  title: string;
  options: string[];
  point: string;
  source: string | null;
  sample: boolean;
  knowledgeNodeId: string | null;
  answer?: number;
  explanation?: string;
  sourceEvidence?: SourceEvidence | null;
}

export interface QuestionDraft {
  title: string;
  options: string[];
  answer: number;
  explanation: string;
  point: string;
  knowledgeNodeId?: string | null;
  source?: string | null;
  sourceEvidence?: SourceEvidence | null;
}

export interface QuestionImport {
  questions: QuestionDraft[];
  deduplicateSimilar?: boolean;
}

export interface QuestionImportResult {
  imported: number;
  skipped: number;
}

export interface AnswerSubmission {
  questionId: string;
  choice: number;
  seconds: number;
  submissionId: string;
  taskId?: string;
}

export interface ReviewDecision {
  mode: "prerequisite" | "current";
  path: Array<{ id: string; label: string }>;
  reason: string;
  evidenceWrong: number;
  evidenceTotal: number;
  taskId: string | null;
  planStatus: "scheduled" | "existing" | "limit";
}

export interface Attempt extends AnswerSubmission {
  source?: string | null;
  id: string;
  courseId: string;
  title: string;
  point: string;
  knowledgeNodeId: string | null;
  sourceEvidence: SourceEvidence | null;
  correct: boolean;
  date: string;
  reviewDecision?: ReviewDecision | null;
}

export interface AnswerResult {
  source?: string | null;
  attempt: Attempt;
  answer: number;
  explanation: string;
  sourceEvidence?: SourceEvidence | null;
  correct: boolean;
  task?: Task | null;
}

export interface StudyNotification {
  id: string;
  taskId: string;
  kind: "due" | "completed";
  title: string;
  body: string;
  target: string;
  createdAt: string;
  read: boolean;
  taskDone: boolean;
}

export interface PracticeDraft {
  index?: number;
  seconds?: number;
  answers?: Record<string, { choice: number; result: AnswerResult }>;
  pendingSubmission?: AnswerSubmission;
}

export interface ChatTurn {
  id: string;
  courseId: string;
  question: string;
  text: string;
  sources: SourceEvidence[];
  questions: QuestionDraft[];
  canPrepareQuestions: boolean;
  mode: string;
  model: string | null;
  createdAt: string;
}

export interface Mistake extends Question {
  reviewed: boolean;
  wrongCount: number;
  lastWrong: Attempt;
  lastAttempt: Attempt;
}

export interface ActivityDay {
  key: string;
  label: string;
  count: number;
}

export interface StudyReport {
  reviewDecisions?: Array<{ attemptId: string; courseId: string; title: string; decision: ReviewDecision }>;
  total: number;
  correct: number;
  rate: number;
  totalSeconds: number;
  minutes: number;
  seconds: number;
  points: Array<{ courseId: string; knowledgeNodeId: string; name: string; count: number; correct: number; rate: number }>;
  days: ActivityDay[];
  maxCount: number;
  range: string;
  timezone: string;
}

export interface Overview {
  totalCourses: number;
  activeCourses: number;
  materialCount: number;
  pendingTasks: number;
  taskCompletion: number;
  attemptCount: number;
  correctRate: number;
  totalSeconds: number;
  recentTasks: Task[];
}

export interface CoachRecommendation {
  courseId: string;
  minutes: number;
  mode: "rules" | "ai";
  status: "ready" | "no_history" | "needs_link" | "drafts" | "model_needed" | "no_evidence";
  focus: { id: string; label: string; wrong: number; total: number; groupTitle?: string } | null;
  evidence: SourceEvidence[];
  questions: Array<Pick<Question, "id" | "title">>;
  checks: string[];
}

export interface CoachHistory extends CoachRecommendation {
  id: string;
  courseName: string;
  goal: string;
  createdAt: string;
}
