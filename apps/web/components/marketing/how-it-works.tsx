import { CheckCircle2Icon, MessageSquareIcon, SearchIcon, SparklesIcon } from "lucide-react";

const STEPS = [
  {
    icon: SearchIcon,
    title: "1. Ask a question",
    description: "Select your education level, class, and subject, then ask anything — like \"What is photosynthesis?\"",
  },
  {
    icon: SparklesIcon,
    title: "2. Retrieve & reason",
    description: "UEIE retrieves relevant curriculum content and builds a grounded prompt — no generic, ungrounded answers.",
  },
  {
    icon: MessageSquareIcon,
    title: "3. Get a full explanation",
    description: "Receive an answer with key points, worked examples, practice questions, and learning outcomes.",
  },
  {
    icon: CheckCircle2Icon,
    title: "4. Practice & get marked",
    description: "Generate a test on the same topic, answer it, and get an instant, explained score.",
  },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-t border-border/60">
      <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">How UEIE works</h2>
          <p className="mt-4 text-muted-foreground">From question to explained answer in seconds.</p>
        </div>
        <ol className="mt-12 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((step) => (
            <li key={step.title} className="flex flex-col items-center text-center">
              <span className="flex size-12 items-center justify-center rounded-full bg-gradient-brand text-white shadow-glow-primary">
                <step.icon className="size-6" />
              </span>
              <h3 className="mt-4 font-semibold">{step.title}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{step.description}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
