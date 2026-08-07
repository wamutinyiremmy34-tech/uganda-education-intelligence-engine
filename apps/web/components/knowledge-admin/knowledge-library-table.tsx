"use client";

import * as React from "react";
import Link from "next/link";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  type SortingState,
  useReactTable,
} from "@tanstack/react-table";
import { ArrowDownIcon, ArrowUpIcon, ArrowUpDownIcon, EyeIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Pagination } from "@/components/ui/pagination";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CKO_STATUS_LABELS, SUBJECT_AREA_LABELS, EDUCATION_LEVEL_LABELS } from "@/types/curriculum";
import type { KnowledgeListItem, PaginationMeta } from "@/types/api";

const columnHelper = createColumnHelper<KnowledgeListItem>();

function SortableHeader({ label, sorted, onClick }: { label: string; sorted: false | "asc" | "desc"; onClick: () => void }) {
  const Icon = sorted === "asc" ? ArrowUpIcon : sorted === "desc" ? ArrowDownIcon : ArrowUpDownIcon;
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex items-center gap-1 font-medium text-muted-foreground hover:text-foreground"
    >
      {label}
      <Icon className="size-3.5" />
    </button>
  );
}

const columns = [
  columnHelper.accessor("cko_id", {
    header: ({ column }) => (
      <SortableHeader label="CKO ID" sorted={column.getIsSorted()} onClick={() => column.toggleSorting()} />
    ),
    cell: (info) => <span className="font-mono text-xs">{info.getValue()}</span>,
  }),
  columnHelper.accessor("display_title", {
    header: ({ column }) => (
      <SortableHeader label="Title" sorted={column.getIsSorted()} onClick={() => column.toggleSorting()} />
    ),
  }),
  columnHelper.accessor("subject_area", {
    header: ({ column }) => (
      <SortableHeader label="Subject" sorted={column.getIsSorted()} onClick={() => column.toggleSorting()} />
    ),
    cell: (info) => SUBJECT_AREA_LABELS[info.getValue()] ?? info.getValue(),
  }),
  columnHelper.accessor("education_level", {
    header: ({ column }) => (
      <SortableHeader label="Education Level" sorted={column.getIsSorted()} onClick={() => column.toggleSorting()} />
    ),
    cell: (info) => EDUCATION_LEVEL_LABELS[info.getValue()] ?? info.getValue(),
  }),
  columnHelper.accessor("grade_or_year", {
    header: ({ column }) => (
      <SortableHeader label="Grade" sorted={column.getIsSorted()} onClick={() => column.toggleSorting()} />
    ),
  }),
  columnHelper.accessor("topic_name", { header: "Topic" }),
  columnHelper.accessor("status", {
    header: "Knowledge Type",
    cell: (info) => <Badge variant="outline">{CKO_STATUS_LABELS[info.getValue()] ?? info.getValue()}</Badge>,
  }),
  columnHelper.accessor("curriculum_version_id", {
    header: "Curriculum Version",
    cell: (info) => info.getValue() ?? <TooltipHint label="Not set on this CKO" />,
  }),
  columnHelper.accessor("created_at", {
    header: ({ column }) => (
      <SortableHeader label="Created" sorted={column.getIsSorted()} onClick={() => column.toggleSorting()} />
    ),
    cell: (info) => new Date(info.getValue()).toLocaleDateString(),
  }),
  columnHelper.display({
    id: "embedding_status",
    header: "Embedding Status",
    cell: () => <TooltipHint label="Only shown on the detail page — GET /knowledge doesn't return per-row index status" />,
  }),
  columnHelper.display({
    id: "actions",
    header: "Actions",
    cell: (info) => (
      <Button variant="ghost" size="sm" asChild>
        <Link href={`/admin/knowledge/library/${encodeURIComponent(info.row.original.cko_id)}`}>
          <EyeIcon />
          View
        </Link>
      </Button>
    ),
  }),
];

function TooltipHint({ label }: { label: string }) {
  return (
    <Badge variant="outline" title={label} className="text-muted-foreground">
      —
    </Badge>
  );
}

export function KnowledgeLibraryTable({
  data,
  pagination,
  page,
  onPageChange,
}: {
  data: KnowledgeListItem[];
  pagination: PaginationMeta;
  page: number;
  onPageChange: (page: number) => void;
}) {
  const [sorting, setSorting] = React.useState<SortingState>([]);
  const table = useReactTable({
    data,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  return (
    <div className="flex flex-col gap-4">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <TableHead key={header.id}>
                  {header.isPlaceholder ? null : flexRender(header.column.columnDef.header, header.getContext())}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.map((row) => (
            <TableRow key={row.id}>
              {row.getVisibleCells().map((cell) => (
                <TableCell key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <Pagination page={page} pageCount={pagination.total_pages} onPageChange={onPageChange} />
    </div>
  );
}
