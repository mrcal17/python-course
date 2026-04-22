import { useState } from 'react';
import type { MCQQuestion, AnswerResult } from './types';

interface MCQProps {
  question: MCQQuestion;
  onAnswer: (result: AnswerResult) => void;
}

export default function MCQ({ question, onAnswer }: MCQProps): JSX.Element {
  const [selected, setSelected] = useState<number | null>(null);
  const [submitted, setSubmitted] = useState<boolean>(false);

  const handleSubmit = (): void => {
    if (selected === null || submitted) return;
    setSubmitted(true);
    onAnswer({ questionId: question.id, correct: selected === question.answer });
  };

  const choiceClass = (index: number): string => {
    const base =
      'flex items-start gap-3 rounded-lg border p-3 cursor-pointer transition-colors';
    if (!submitted) {
      return `${base} border-neutral-700 bg-neutral-900 hover:bg-neutral-800 text-neutral-100`;
    }
    if (index === question.answer) {
      return `${base} border-green-600 bg-green-700 text-white`;
    }
    if (index === selected && index !== question.answer) {
      return `${base} border-red-600 bg-red-700 text-white`;
    }
    return `${base} border-neutral-700 bg-neutral-900 text-neutral-400`;
  };

  return (
    <div className="rounded-lg border border-neutral-700 bg-neutral-950 p-4 text-neutral-100">
      <p className="mb-4 text-lg font-medium">{question.question}</p>
      <div className="flex flex-col gap-2">
        {question.choices.map((choice, index) => (
          <label key={index} className={choiceClass(index)}>
            <input
              type="radio"
              name={`mcq-${question.id}`}
              value={index}
              checked={selected === index}
              disabled={submitted}
              onChange={() => setSelected(index)}
              className="mt-1"
            />
            <span>{choice}</span>
          </label>
        ))}
      </div>
      <button
        type="button"
        onClick={handleSubmit}
        disabled={selected === null || submitted}
        className="mt-4 bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white disabled:opacity-40"
      >
        Submit
      </button>
      {submitted && question.explanation && (
        <details className="mt-4 rounded-lg border border-neutral-700 bg-neutral-900 p-3">
          <summary className="cursor-pointer text-neutral-200 font-medium">
            Explanation
          </summary>
          <p className="mt-2 text-neutral-300 whitespace-pre-wrap">
            {question.explanation}
          </p>
        </details>
      )}
    </div>
  );
}
