"use client";

import { motion } from "framer-motion";
import { BarChart3Icon, FileSearchIcon, MessageCircleIcon, ShieldCheckIcon, TimerIcon, UploadCloudIcon } from "lucide-react";

import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const FEATURES = [
  {
    icon: MessageCircleIcon,
    title: "AI tutor, grounded in curriculum",
    description:
      "Ask any question and get an answer retrieved from real curriculum content — with key points, examples, practice questions, and learning outcomes.",
  },
  {
    icon: TimerIcon,
    title: "Instant practice tests",
    description:
      "Generate a computer-based test for any subject, class, and difficulty, sourced from real curriculum-authored questions — never hallucinated.",
  },
  {
    icon: ShieldCheckIcon,
    title: "Automatic, explained marking",
    description:
      "Submit your answers and get an instant score with a full explanation for every question, right or wrong.",
  },
  {
    icon: FileSearchIcon,
    title: "Searchable knowledge base",
    description: "Filter and search the curriculum repository by subject, class, topic, and curriculum version.",
  },
  {
    icon: UploadCloudIcon,
    title: "Document ingestion for admins",
    description: "Upload PDF, DOCX, or TXT curriculum documents and track processing, quality, and duplicates.",
  },
  {
    icon: BarChart3Icon,
    title: "Progress you can see",
    description: "Track recent questions, subjects, and continue right where you left off.",
  },
];

export function Features() {
  return (
    <section id="features" className="border-t border-border/60">
      <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">Everything a learner needs, in one place</h2>
          <p className="mt-4 text-muted-foreground">
            Built on a real retrieval-augmented pipeline — not a generic chatbot wrapper.
          </p>
        </div>
        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feature, index) => (
            <motion.div
              key={feature.title}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: (index % 3) * 0.08 }}
            >
              <Card className="h-full transition-all hover:-translate-y-0.5 hover:shadow-glow-primary">
                <CardHeader>
                  <span className="flex size-11 items-center justify-center rounded-xl bg-gradient-brand text-white">
                    <feature.icon className="size-5" />
                  </span>
                  <CardTitle className="mt-3">{feature.title}</CardTitle>
                  <CardDescription>{feature.description}</CardDescription>
                </CardHeader>
              </Card>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
