"use client";

import Link from "next/link";
import { AtomIcon, BookOpenIcon, CalculatorIcon, FlaskConicalIcon, GlobeIcon, LandmarkIcon } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { SUBJECT_AREA_LABELS, type SubjectArea } from "@/types/curriculum";

const FEATURED_SUBJECTS: { subject: SubjectArea; icon: React.ComponentType<{ className?: string }> }[] = [
  { subject: "mathematics", icon: CalculatorIcon },
  { subject: "english", icon: BookOpenIcon },
  { subject: "science", icon: FlaskConicalIcon },
  { subject: "biology", icon: AtomIcon },
  { subject: "geography", icon: GlobeIcon },
  { subject: "history", icon: LandmarkIcon },
];

export function SubjectGrid() {
  return (
    <div>
      <h2 className="mb-3 text-sm font-semibold text-muted-foreground">Subjects</h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {FEATURED_SUBJECTS.map(({ subject, icon: Icon }) => (
          <Link key={subject} href={`/tutor?subject=${subject}`}>
            <Card className="h-full py-4 transition-all hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-glow-primary">
              <CardContent className="flex flex-col items-center gap-2 px-4 text-center">
                <span className="flex size-10 items-center justify-center rounded-xl bg-gradient-brand text-white">
                  <Icon className="size-5" />
                </span>
                <span className="text-sm font-medium">{SUBJECT_AREA_LABELS[subject]}</span>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
