import colorsys
import numpy as np
import pandas as pd
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from model.foundation import Subject, ProblemContext
from dataio.checkpoint import load_checkpoint


# This was too routine to do it myself, and the learning curve for visualisation is quite high for my current level
# Hence, this was completely AI generated.

def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 3:
        hex_color = ''.join(c * 2 for c in hex_color)
    return (
        int(hex_color[0:2], 16) / 255.0,
        int(hex_color[2:4], 16) / 255.0,
        int(hex_color[4:6], 16) / 255.0,
    )

def _is_readable(hex_color: str) -> bool:
    r, g, b = _hex_to_rgb(hex_color)
    brightness = 0.299 * r + 0.587 * g + 0.114 * b
    return 0.25 < brightness < 0.85


def _readable_palette(size: int = 128) -> list[str]:
    """Generate a sequence of visually distinct, readable hex colors."""
    palette: list[str] = []
    hue = 0.0
    # Golden-ratio conjugate gives well-spaced hues around the wheel.
    golden_ratio = 0.618033988749895
    while len(palette) < size:
        hue = (hue + golden_ratio) % 1.0
        rgb = colorsys.hsv_to_rgb(hue, 0.60, 0.92)
        hex_color = "#{:02x}{:02x}{:02x}".format(
            int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255)
        )
        if _is_readable(hex_color):
            palette.append(hex_color)
    return palette

def _style_sheet(worksheet, n_data_rows, n_data_cols, subject_colors, class_colors, subject_color_key="subject"):
    """
    Apply uniform styling to any timetable sheet.
    """
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin'))

    for row in worksheet.iter_rows(
            min_row=1, max_row=n_data_rows + 1,
            min_col=1, max_col=n_data_cols + 1):
        for cell in row:
            cell.alignment = Alignment(
                horizontal='center', vertical='center', wrap_text=True)
            cell.border = thin_border
            if cell.row == 1 or cell.column == 1:
                cell.font = Font(bold=True)
                continue
            
            cell_value = str(cell.value) if cell.value is not None else ""
            
            if subject_color_key == "subject":
                # colour by subject type — first token before \n  e.g. "Maths"
                key = cell_value.split('\n')[0] if '\n' in cell_value else cell_value
                palette = subject_colors
            else:
                # colour by class name — extract from inside parentheses
                try:
                    key = cell_value.split('(')[1].split(')')[0]
                except IndexError:
                    key = cell_value
                palette = class_colors
                
            if key in palette:
                hc = palette[key]
                cell.fill = PatternFill(start_color=hc, end_color=hc, fill_type="solid")
    
    for col in worksheet.columns:
        worksheet.column_dimensions[col[0].column_letter].width = 15
    for r in range(2, n_data_rows + 2):
        worksheet.row_dimensions[r].height = 40

def _build_teacher_grid(individual, context):
    teacher_grid = {t: [None] * context.slots for t in context.set_teachers}
    
    for c_idx, class_schedule in enumerate(individual):
        c_name = context.class_list[c_idx]
        for slot_idx, subject in enumerate(class_schedule):
            if subject is None:
                continue
            for teacher in subject.teachers:
                entry = (subject.subject_type, c_name)
                existing = teacher_grid[teacher][slot_idx]
                if existing is None:
                    teacher_grid[teacher][slot_idx] = entry
                elif existing != entry:
                    if isinstance(existing, list):
                        existing.append(entry)
                    else:
                        teacher_grid[teacher][slot_idx] = [existing, entry]
    return teacher_grid

def visualize_schedule(individual, context, filename="School_Timetable_Tabu.xlsx"):
    days_labels   = [f"Day {i+1}"    for i in range(context.days_per_week)]
    period_labels = [f"Period {i+1}" for i in range(context.periods_per_day)]
    
    teacher_grid = _build_teacher_grid(individual, context)
    
    # Pre-compute color palettes
    css_colors = _readable_palette(128)
    
    subject_colors = {"FREE": "FFFFFF"}
    for i, sn in enumerate(context.set_subject_types):
        subject_colors[sn] = css_colors[i % len(css_colors)][1:]
        
    class_colors = {"FREE": "FFFFFF"}
    for i, cn in enumerate(context.class_list):
        class_colors[cn] = css_colors[(i * 7 + 11) % len(css_colors)][1:]

    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        # ── Class sheets ───────────────────────────────────────────
        for i, class_schedule in enumerate(individual):
            sheet_name = context.class_list[i]
            grid_data  = []
            raw_grid   = np.array(class_schedule, dtype=object).reshape((context.days_per_week, context.periods_per_day))

            for row in raw_grid:
                row_text = []
                for subject in row:
                    if subject is None:
                        row_text.append("FREE")
                    else:
                        teacher_str = ",".join(subject.teachers) \
                                      if len(subject.teachers) > 1 else subject.teachers[0]
                        row_text.append(f"{subject.subject_type}\n({teacher_str})")
                grid_data.append(row_text)

            df = pd.DataFrame(grid_data, columns=period_labels, index=days_labels)
            df.to_excel(writer, sheet_name=sheet_name)
            _style_sheet(writer.sheets[sheet_name], context.days_per_week, context.periods_per_day, subject_colors, class_colors, "subject")

        # ── Teacher sheets ─────────────────────────────────────────
        for teacher in context.set_teachers:
            slots = teacher_grid[teacher]
            if all(s is None for s in slots):
                continue

            grid_data = []
            raw_grid  = np.array(slots, dtype=object).reshape((context.days_per_week, context.periods_per_day))

            for row in raw_grid:
                row_text = []
                for entry in row:
                    if entry is None:
                        row_text.append("FREE")
                    elif isinstance(entry, list):
                        parts = [f"{s}\n({c})" for s, c in entry]
                        row_text.append(" | ".join(parts))
                    else:
                        subj_type, cls = entry
                        row_text.append(f"{subj_type}\n({cls})")
                grid_data.append(row_text)

            sheet_name = f"T_{teacher}"
            df = pd.DataFrame(grid_data, columns=period_labels, index=days_labels)
            df.to_excel(writer, sheet_name=sheet_name)
            _style_sheet(writer.sheets[sheet_name], context.days_per_week, context.periods_per_day, subject_colors, class_colors, "class")

    print(f"[Export] Timetable saved → '{filename}'")

def visualize_from_checkpoint(problem_csv_path, config_toml_path, checkpoint_file: str, filename="School_Timetable_Tabu.xlsx"):
    subjects = read_problem_csv(problem_csv_path)
    config  = read_config_toml(config_toml_path)
    context = build_problem_context(subjects, config)

    (best_solution, t) = load_checkpoint(checkpoint_file)
    visualize_schedule(best_solution, context, filename)
