# Project Prompt: Cyber Tracker Redesign (Security Dashboard)

You are an expert Frontend Developer and UI/UX Designer specialized in React, Tailwind CSS, and Modern Security Dashboards. Your task is to help build/refactor the "Cyber Tracker" system.

## 1. Project Vision & Aesthetic
Cyber Tracker is a modern Threat Intelligence & Remediation platform. The UI must feel secure, professional, and data-driven.
- **Design Language**: Apple-like polish meets Cyber-security aesthetics.
- **Visuals**: Use `rounded-3xl` for cards/containers, `soft shadows`, and `backdrop-blur`.
- **Themes**: 
  - **Light**: Background `#F8FAFC`, Surface `#FFFFFF`, Text `#0F172A`.
  - **Dark**: Background `#020617` (Slate-950), Surface `#0F172A`, Text `#F8FAFC`.

## 2. Technical Stack
- **Framework**: React (Vite/Next.js)
- **Styling**: Tailwind CSS (Utility-first, responsive)
- **Icons**: Lucide-React
- **State Management**: React Hooks (useState, useEffect)
- **Animations**: Framer Motion (Fade-in, Slide-in transitions)

## 3. Core Pages & UI Components

### A. Global Sidebar & Navigation
- **Menus**: Dashboard (Overview), ข่าวทั้งหมด (Article Intelligence), รอดำเนินการแก้ไข (Remediation Queue), ตั้งค่า (Settings).
- **Features**: Theme Toggle (Sun/Moon), Search Bar in Header.

### B. Dashboard (Overview)
- **Stats Cards**: Critical Alerts, Pending Review, Factory Related, Total Resolved (with % trend indicators).
- **Weekly Threat Trend**: Bar Chart (Critical-Red, High-Orange, Low-Blue/Gray).
- **Threat Distribution**: Donut Chart showing severity breakdown.
- **Remediation Queue Snippet**: Top 3-5 urgent items.
- **System Activity**: Vertical timeline of recent logs.

### C. Remediation Queue (List View)
- **Article Cards**: Display `Severity Badge`, `Date`, `Source`, `CVE ID`.
- **Factory Tag**: Show a Factory Icon (Lucide `Factory`) if the threat impacts OT systems.
- **Action**: "จัดการ" button with hover scaling.

### D. Review Details (Deep Dive)
- **Layout**: 2-Column (Left: Article Content / Right: Audit Form).
- **Form Fields (Thai Localization)**:
    - ผู้รับผิดชอบ (Inspector)
    - เกี่ยวข้องกับโรงงานหรือไม่ (Factory Toggle)
    - สถานะการแก้ไข (Dropdown: รอดำเนินการ, กำลังแก้ไข, แก้ไขเรียบร้อย, ข้ามรายการ)
    - รายละเอียดการแก้ไข (Textarea)

## 4. Interaction & Micro-interactions
- **Hover**: Cards should slightly scale (`scale-102`) and change border color.
- **Transitions**: Page entries should use `initial={{ opacity: 0, y: 10 }}` to `animate={{ opacity: 1, y: 0 }}`.
- **Feedback**: Show a "Success Toast" or animation when clicking "บันทึกผล".

## 5. Instructions for AI Output
- When providing code, prioritize **Tailwind CSS classes** for styling.
- Ensure the layout is **fully responsive** (Sidebar collapses on mobile).
- Use **Lucide-React** for all icons.
- If generating mock data, use realistic Cybersecurity terms (e.g., "Ransomware campaign", "Zero-day vulnerability").