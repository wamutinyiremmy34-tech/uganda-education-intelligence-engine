import { Badge } from "@/components/ui/badge";
import { EDUCATION_LEVEL_LABELS, SUBJECT_AREA_LABELS, type EducationLevel, type SubjectArea } from "@/types/curriculum";

const LEVELS = Object.keys(EDUCATION_LEVEL_LABELS) as EducationLevel[];
const FEATURED_SUBJECTS: SubjectArea[] = [
  "mathematics",
  "english",
  "science",
  "biology",
  "chemistry",
  "physics",
  "geography",
  "history",
  "ict",
  "commerce",
  "agriculture",
  "kiswahili",
];

export function SupportedCurriculum() {
  return (
    <section id="curriculum" className="border-t border-border/60 bg-muted/30">
      <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">Aligned to the Uganda NCDC curriculum</h2>
          <p className="mt-4 text-muted-foreground">
            From nursery through tertiary and vocational education, across every core subject.
          </p>
        </div>

        <div className="mt-10 flex flex-wrap justify-center gap-2">
          {LEVELS.map((level) => (
            <Badge key={level} variant="outline" className="px-3 py-1.5 text-sm">
              {EDUCATION_LEVEL_LABELS[level]}
            </Badge>
          ))}
        </div>

        <div className="mt-6 flex flex-wrap justify-center gap-2">
          {FEATURED_SUBJECTS.map((subject) => (
            <Badge key={subject} variant="secondary" className="px-3 py-1.5 text-sm">
              {SUBJECT_AREA_LABELS[subject]}
            </Badge>
          ))}
          <Badge variant="secondary" className="px-3 py-1.5 text-sm">
            + 7 more
          </Badge>
        </div>
      </div>
    </section>
  );
}
