export interface BaseQuestion {
  id: string;
  explanation?: string;
  section?: string;
  sectionTitle?: string;
}

export interface MCQQuestion extends BaseQuestion {
  type: 'mcq';
  question: string;
  choices: string[];
  answer: number;
}

export interface PredictOutputQuestion extends BaseQuestion {
  type: 'predict-output';
  code: string;
  accepted: string[];
}

export interface FixBugQuestion extends BaseQuestion {
  type: 'fix-bug';
  prompt: string;
  starter: string;
  tests: string;
}

export interface RefactorQuestion extends BaseQuestion {
  type: 'refactor';
  prompt: string;
  starter: string;
  tests: string;
}

export interface ShortAnswerQuestion extends BaseQuestion {
  type: 'short-answer';
  question: string;
  reference: string;
}

export type Question =
  | MCQQuestion
  | PredictOutputQuestion
  | FixBugQuestion
  | RefactorQuestion
  | ShortAnswerQuestion;

export interface AnswerResult {
  questionId: string;
  correct: boolean;
}
