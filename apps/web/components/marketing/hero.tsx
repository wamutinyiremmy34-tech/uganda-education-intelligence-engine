"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRightIcon, SparklesIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const fadeUp = {
  hidden: { opacity: 0, y: 16 },
  show: (delay: number) => ({ opacity: 1, y: 0, transition: { duration: 0.6, delay, ease: "easeOut" as const } }),
};

export function Hero() {
  return (
    <section
      className="relative overflow-hidden bg-[var(--brand-navy)] bg-cover bg-center"
      style={{ backgroundImage: "url(/hero-bg.png)" }}
    >
      <div aria-hidden className="pointer-events-none absolute inset-0 bg-gradient-brand-radial" />
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "linear-gradient(180deg, color-mix(in oklch, var(--brand-navy) 82%, transparent) 0%, color-mix(in oklch, var(--brand-navy) 58%, transparent) 45%, color-mix(in oklch, var(--brand-navy) 88%, transparent) 100%)",
        }}
      />
      <div aria-hidden className="pointer-events-none absolute inset-0 ring-noise opacity-30" />

      <div className="relative mx-auto flex max-w-6xl flex-col items-center gap-6 px-4 py-20 text-center sm:px-6 md:py-28">
        <motion.div initial="hidden" whileInView="show" viewport={{ once: true }} custom={0} variants={fadeUp}>
          <Badge variant="outline" className="glass-dark gap-1.5 border-white/15 py-1.5 text-white">
            <SparklesIcon className="size-3.5" />
            Curriculum-aligned AI tutoring for Uganda
          </Badge>
        </motion.div>

        <motion.h1
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          custom={0.1}
          variants={fadeUp}
          className="max-w-3xl text-3xl font-bold tracking-tight text-balance text-white sm:text-4xl md:text-5xl"
        >
          Every learner deserves a tutor who knows the{" "}
          <span className="text-gradient-brand">Ugandan curriculum</span>
        </motion.h1>

        <motion.p
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          custom={0.2}
          variants={fadeUp}
          className="max-w-2xl text-lg text-balance text-white/80"
        >
          UEIE answers curriculum questions, generates practice tests, and marks them automatically —
          grounded in real NCDC/UNEB content, not generic answers.
        </motion.p>

        <motion.div
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          custom={0.3}
          variants={fadeUp}
          className="flex flex-col gap-3 sm:flex-row"
        >
          <Button size="lg" asChild>
            <Link href="/register">
              Start learning free
              <ArrowRightIcon />
            </Link>
          </Button>
          <Button
            size="lg"
            variant="outline"
            asChild
            className="glass-dark border-white/20 text-white hover:bg-white/10 hover:text-white"
          >
            <Link href="#how-it-works">See how it works</Link>
          </Button>
        </motion.div>

        <motion.dl
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          custom={0.4}
          variants={fadeUp}
          className="mt-8 grid w-full max-w-2xl grid-cols-3 gap-4 border-t border-white/15 pt-8"
        >
          <div>
            <dt className="sr-only">Curriculum levels supported</dt>
            <dd className="text-2xl font-semibold text-white">6</dd>
            <p className="text-xs text-white/70">Education levels</p>
          </div>
          <div>
            <dt className="sr-only">Subjects supported</dt>
            <dd className="text-2xl font-semibold text-white">19</dd>
            <p className="text-xs text-white/70">Subjects covered</p>
          </div>
          <div>
            <dt className="sr-only">Automatic marking</dt>
            <dd className="text-2xl font-semibold text-white">100%</dd>
            <p className="text-xs text-white/70">Automatic marking</p>
          </div>
        </motion.dl>
      </div>
    </section>
  );
}
