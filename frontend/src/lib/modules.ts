/** Studio modules, the phase that builds each one, and what it will do. */
export type StudioModule = {
  href: string;
  label: string;
  phase: number | null;
  /** Built and usable now (shown as Ready instead of a phase badge). */
  ready?: boolean;
  summary: string;
  planned: string[];
};

export const MODULES: StudioModule[] = [
  {
    href: "/",
    label: "Dashboard",
    phase: null,
    summary: "Your projects at a glance.",
    planned: [],
  },
  {
    href: "/cross-stitch",
    label: "Cross Stitch",
    phase: null,
    ready: true,
    summary: "Turn an image into a counted cross stitch chart with DMC threads and three PDF editions.",
    planned: [],
  },
  {
    href: "/design-studio",
    label: "Design Studio",
    phase: 2,
    summary: "Generate and refine crochet designs from text or reference images.",
    planned: [
      "Text-to-image and reference-to-image generation",
      "Reference editing that preserves colour, shape, proportion and yarn texture",
      "Multiple variations and full image history",
    ],
  },
  {
    href: "/pattern-writer",
    label: "Pattern Writer",
    phase: 3,
    summary: "Write complete patterns with materials, gauge, rounds and assembly.",
    planned: [
      "Amigurumi, clothing, flowers, baby, home decor and accessories",
      "US terminology with UK conversion",
      "Materials, gauge, abbreviations, stitch counts and assembly",
    ],
  },
  {
    href: "/validation",
    label: "Validation",
    phase: 4,
    summary: "Check stitch counts and structure before anything is published.",
    planned: [
      "Stitch count, increase and decrease checks",
      "Repeat validation and missing round detection",
      "Warnings for uncertain instructions",
    ],
  },
  {
    href: "/pdf-builder",
    label: "PDF Builder",
    phase: 5,
    summary: "Lay out printable, professional pattern PDFs.",
    planned: [
      "Cover, materials, instructions, images and diagrams",
      "Copyright page and page numbering",
      "Print-ready export",
    ],
  },
  {
    href: "/quality-control",
    label: "Quality Control",
    phase: 6,
    summary: "Review, approve and track every revision.",
    planned: ["Image and pattern review", "Missing information detection", "Manual approval and revision history"],
  },
];

export const CATEGORIES = ["Amigurumi", "Clothing", "Flowers", "Baby", "Home decor", "Accessories"];
