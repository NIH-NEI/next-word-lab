# Show usage before requiring optional analysis packages.
early_args <- commandArgs(trailingOnly=TRUE)
if (!length(early_args) || "--help" %in% early_args) {
 cat("Usage: Rscript analyze_workshop_data.R --input INPUT.tsv --output OUTPUT_DIR\n")
 quit(status=0)
}
# ==============================================================================
# Title: Statistical Analysis & Visualization for LLM Literacy Workshop Pilot
# Project: Transformer-in-Paper and The Next Word Lab (NEI / NIH)
# Portable adaptation: input/output locations and cohort size are determined at runtime.
# Historical scoring keys retained; this does not validate the questionnaire.
# ==============================================================================

# 1. Install/Load Required Packages
required_pkgs <- c("tidyverse", "boot", "scales", "patchwork")
missing_pkgs <- required_pkgs[!vapply(required_pkgs, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing_pkgs)) stop("Install the documented R packages first: ", paste(missing_pkgs, collapse = ", "))
library(tidyverse)
library(boot)
library(scales)
library(patchwork)


# Explicit paths; no author directories and no implicit package installation.
args <- commandArgs(trailingOnly = TRUE)
if ("--help" %in% args || !length(args)) {
  cat("Usage: Rscript analyze_workshop_data.R --input INPUT.tsv --output OUTPUT_DIR\n",
      "Use the explicitly synthetic example to check this code. No participant data ship here.\n")
  quit(status = 0)
}
option <- function(name) {
  i <- match(name, args)
  if (is.na(i) || i == length(args) || startsWith(args[i+1], "--")) stop("Missing ", name)
  args[i+1]
}
input_path <- normalizePath(option("--input"), mustWork = TRUE)
output_path <- option("--output")
dir.create(output_path, recursive = TRUE, showWarnings = FALSE)
output_path <- normalizePath(output_path, mustWork = TRUE)
setwd(output_path)
source_data <- read_tsv(input_path, na = c("", "NA"), col_types = cols(.default = "c"), show_col_types = FALSE)
needed <- c("participant_id", "stage", "matched_pair", as.character(1:9), "101", "102", "103", "104", "11", "12")
if (!all(needed %in% names(source_data))) stop("Missing input columns: ", paste(setdiff(needed,names(source_data)),collapse=", "))
if (any(is.na(source_data$participant_id) | !nzchar(trimws(source_data$participant_id)))) stop("Participant IDs must be nonblank.")
if (any(!source_data$stage %in% c("before","after"))) stop("stage must be before or after.")
if (anyDuplicated(source_data[c("participant_id","stage")])) stop("Duplicate ID/stage records would make pairing ambiguous.")
flags <- toupper(trimws(source_data$matched_pair))
if (any(is.na(flags) | !flags %in% c("TRUE","FALSE"))) stop("matched_pair must be TRUE or FALSE.")
paired_ids <- names(which(table(source_data$participant_id) == 2))
if (any(as.logical(flags) != (source_data$participant_id %in% paired_ids))) stop("matched_pair disagrees with observed before/after records.")
for (col in c(as.character(1:9), "101","102","103","104")) {
  values <- toupper(trimws(source_data[[col]])); allowed <- if (col %in% as.character(1:9)) LETTERS[1:5] else LETTERS[1:3]
  if (any(!is.na(values) & !values %in% allowed)) stop("Invalid response in column ",col)
  source_data[[col]] <- values
}
if (length(paired_ids)<2) stop("At least two complete pairs are needed for these paired summaries.")
N_MATCHED <- length(paired_ids)
N_BASELINE <- sum(source_data$stage=="before")
N_POST <- sum(source_data$stage=="after")
writeLines(c(paste("R",getRversion()), capture.output(sessionInfo())), "session-info.txt")

# ==============================================================================
# 2. Load Data & Standardize Column Names
# ==============================================================================
raw_df <- source_data %>%
  mutate(
    matched_pair = as.logical(matched_pair),
    stage = factor(if_else(stage == "before", "Pre", "Post"), levels = c("Pre", "Post"))
  ) %>%
  rename(
    q1 = `1`, q2 = `2`, q3 = `3`, q4 = `4`, q5 = `5`,
    q6 = `6`, q7 = `7`, q8 = `8`, q9 = `9`,
    q10_1 = `101`, q10_2 = `102`, q10_3 = `103`, q10_4 = `104`,
    q11_text = `11`, q12_text = `12`
  ) %>%
  mutate(across(q1:q10_4, toupper))

# Official Answer Keys
mcq_keys <- c(
  q1 = "B", # Next-piece scoring
  q2 = "C", # Learned text pattern
  q3 = "D", # Temporary working numbers
  q4 = "B", # Mix visible values
  q5 = "A", # Next-piece omission
  q6 = "B", # Learned specialist patterns
  q7 = "C", # Zero temperature selection
  q8 = "A", # Next-piece probability
  q9 = "C"  # Overly restrictive
)

matrix_keys <- c(
  q10_1 = "A", # Python -> R (Low verification)
  q10_2 = "B", # IRBP mutant existence (Rigorous verification)
  q10_3 = "A", # Routine animal email (Low verification)
  q10_4 = "B"  # Grant citations (Rigorous verification)
)

item_labels <- c(
  q1 = "Q1: Hallucination Cause",
  q2 = "Q2: Synthetic Citations",
  q3 = "Q3: Context vs. Weights",
  q4 = "Q4: Attention Role",
  q5 = "Q5: Summary Caveats",
  q6 = "Q6: Uveitis Fine-Tuning",
  q7 = "Q7: Output Repeatability",
  q8 = "Q8: 85% Token Probability",
  q9 = "Q9: Blanket Cynicism"
)

# ==============================================================================
# 3. Classify MCQ Responses (Q1-Q9) into 3 Cognitive States
# ==============================================================================
mcq_long <- raw_df %>%
  select(participant_id, stage, matched_pair, q1:q9) %>%
  pivot_longer(cols = q1:q9, names_to = "item", values_to = "response") %>%
  mutate(
    correct_key = mcq_keys[item],
    item_label = factor(item_labels[item], levels = item_labels),
    state = case_when(
      is.na(response) | response == "E" ~ "Not sure/blank",
      response == correct_key           ~ "Keyed correct",
      TRUE                              ~ "Other response"
    ),
    state = factor(state, levels = c("Other response", "Not sure/blank", "Keyed correct")),
    is_correct = if_else(state == "Keyed correct", 1, 0),
    is_misconception = if_else(state == "Other response", 1, 0),
    is_uncertain = if_else(state == "Not sure/blank", 1, 0)
  )

# ==============================================================================
# 4. Evaluate Q10 Task-Suitability Matrix (101, 102, 103, 104)
# ==============================================================================
matrix_long <- raw_df %>%
  select(participant_id, stage, matched_pair, q10_1:q10_4) %>%
  pivot_longer(cols = q10_1:q10_4, names_to = "task", values_to = "response") %>%
  mutate(
    correct_key = matrix_keys[task],
    is_correct = if_else(!is.na(response) & response == correct_key, 1, 0),
    state = case_when(
      is.na(response) | response == "C" ~ "Uncertain/Blank",
      response == correct_key           ~ "Correct",
      TRUE                              ~ "Incorrect"
    )
  )

matrix_scores <- matrix_long %>%
  group_by(participant_id, stage, matched_pair) %>%
  summarise(
    matrix_score = sum(is_correct),
    matrix_answered = sum(!is.na(response)),
    .groups = "drop"
  )

# ==============================================================================
# 5. Participant-Level Composite Scores (N = 10 Matched Pairs)
# ==============================================================================
core_items <- c("q1", "q2", "q4", "q6", "q8")

participant_scores <- mcq_long %>%
  group_by(participant_id, stage, matched_pair) %>%
  summarise(
    total_score = sum(is_correct),
    core_mech_score = sum(is_correct[item %in% core_items]),
    other_response_count = sum(is_misconception),
    not_sure_or_blank_count = sum(is_uncertain),
    .groups = "drop"
  ) %>%
  left_join(matrix_scores, by = c("participant_id", "stage", "matched_pair"))

paired_scores <- participant_scores %>%
  filter(matched_pair) %>%
  select(participant_id, stage, total_score, core_mech_score, other_response_count, not_sure_or_blank_count, matrix_score) %>%
  pivot_wider(
    names_from = stage,
    values_from = c(total_score, core_mech_score, other_response_count, not_sure_or_blank_count, matrix_score)
  ) %>%
  mutate(
    delta_total = total_score_Post - total_score_Pre,
    delta_core  = core_mech_score_Post - core_mech_score_Pre,
    delta_misc  = other_response_count_Post - other_response_count_Pre
  )

print(sprintf("=== TABLE 1: INDIVIDUAL MATCHED TRAJECTORIES (N = %d) ===", N_MATCHED))
print(paired_scores)
if (interactive()) View(paired_scores)
write_csv(paired_scores, "Table1_Matched_Participant_Trajectories_matched.csv")

# Compare Matched (N=10) vs Unmatched Baseline (N=2) as required by Section 8.9
unmatched_check <- participant_scores %>%
  filter(stage == "Pre") %>%
  group_by(matched_pair) %>%
  summarise(
    n = n(),
    mean_total_pre = mean(total_score),
    sd_total_pre = sd(total_score),
    mean_core_pre = mean(core_mech_score),
    .groups = "drop"
  )
print(sprintf("=== BASELINE COMPARISON: MATCHED N=%d VS UNMATCHED BASELINE N=%d ===", N_MATCHED,N_BASELINE-N_MATCHED))
print(unmatched_check)
if (interactive()) View(unmatched_check)

# ==============================================================================
# 6. Paired Nonparametric Bootstrap (10,000 Resamples, Seed = 42)
# ==============================================================================
set.seed(42)
boot_mean_diff <- function(data, indices) mean(data[indices], na.rm = TRUE)

run_paired_stats <- function(vec_pre, vec_post, metric_name) {
  diffs <- vec_post - vec_pre
  b_res <- boot(diffs, statistic = boot_mean_diff, R = 10000)
  ci <- if (length(unique(diffs))>1) boot.ci(b_res, type = "perc") else NULL
  bounds <- if (is.null(ci)) rep(mean(diffs),2) else ci$percent[4:5]
  
  t_p <- tryCatch(t.test(vec_post, vec_pre, paired = TRUE)$p.value, error=function(e) NA_real_)
  w_p <- if (all(diffs==0)) NA_real_ else wilcox.test(vec_post, vec_pre, paired = TRUE, exact = FALSE)$p.value
  
  tibble(
    Metric = metric_name,
    Pre_Mean_SD = sprintf("%.2f (%.2f)", mean(vec_pre), sd(vec_pre)),
    Post_Mean_SD = sprintf("%.2f (%.2f)", mean(vec_post), sd(vec_post)),
    Mean_Delta = round(mean(diffs), 2),
    Median_Range = sprintf("%.1f [%.1f to %.1f]", median(diffs), min(diffs), max(diffs)),
    Bootstrap_95_CI = sprintf("[%.2f, %.2f]", bounds[1], bounds[2]),
    Paired_t_p = round(t_p, 4),
    Wilcoxon_p = round(w_p, 4)
  )
}

summary_stats_table <- bind_rows(
  run_paired_stats(paired_scores$total_score_Pre, paired_scores$total_score_Post, "Total MCQ Score (0-9)"),
  run_paired_stats(paired_scores$core_mech_score_Pre, paired_scores$core_mech_score_Post, "Core Mechanistic Score (0-5)"),
  run_paired_stats(paired_scores$other_response_count_Pre, paired_scores$other_response_count_Post, "Other responses (0-9)"),
  run_paired_stats(paired_scores$matrix_score_Pre, paired_scores$matrix_score_Post, "Task Suitability Matrix (0-4)")
)

print(sprintf("=== TABLE 2: PAIRED SCORING SUMMARIES (N = %d MATCHED PAIRS) ===", N_MATCHED))
print(summary_stats_table)
if (interactive()) View(summary_stats_table)
write_csv(summary_stats_table, "Table2_Primary_Statistical_Outcomes_matched.csv")

# ==============================================================================
# 7. Item-by-Item Transition Analysis (N = 10 Matched Pairs)
# ==============================================================================
paired_items <- mcq_long %>%
  filter(matched_pair) %>%
  select(participant_id, item, item_label, stage, response, state, is_correct) %>%
  pivot_wider(names_from = stage, values_from = c(response, state, is_correct))

item_summary <- paired_items %>%
  group_by(item, item_label) %>%
  summarise(
    Pre_Correct = sprintf("%d/%d (%d%%)", sum(is_correct_Pre), n(), round(mean(is_correct_Pre)*100)),
    Post_Correct = sprintf("%d/%d (%d%%)", sum(is_correct_Post), n(), round(mean(is_correct_Post)*100)),
    Net_Gain_pct = sprintf("%+d%%", round((mean(is_correct_Post) - mean(is_correct_Pre))*100)),
    Other_to_Correct = sum(state_Pre == "Other response" & state_Post == "Keyed correct"),
    Unsure_to_Correct  = sum(state_Pre == "Not sure/blank" & state_Post == "Keyed correct"),
    Other_to_Unsure     = sum(state_Pre == "Other response" & state_Post == "Not sure/blank"),
    .groups = "drop"
  )

print(sprintf("=== TABLE 3: ITEM-BY-ITEM PERFORMANCE & TRANSITIONS (N = %d) ===", N_MATCHED))
print(item_summary)
if (interactive()) View(item_summary)
write_csv(item_summary, "Table3_Item_Level_Transitions_matched.csv")

# Task Matrix Breakdown (101-104)
matrix_summary <- matrix_long %>%
  filter(matched_pair) %>%
  group_by(task, stage) %>%
  summarise(
    Correct_n = sum(is_correct),
    Correct_pct = percent(mean(is_correct), accuracy = 1),
    Answered_n = sum(!is.na(response)),
    .groups = "drop"
  ) %>%
  pivot_wider(names_from = stage, values_from = c(Correct_n, Correct_pct, Answered_n))

print(sprintf("=== TABLE 4: SCIENTIFIC TASK MATRIX BREAKDOWN (101-104, N = %d) ===", N_MATCHED))
print(matrix_summary)
if (interactive()) View(matrix_summary)
write_csv(matrix_summary, "Table4_Task_Matrix_Summary_matched.csv")

# ==============================================================================
# 8. PUBLICATION FIGURES (ggplot2)
# ==============================================================================

# --- FIGURE 1: Paired Individual Trajectories & Item State Proportions ---
p1_data <- paired_scores %>%
  select(participant_id, core_mech_score_Pre, core_mech_score_Post) %>%
  pivot_longer(cols = -participant_id, names_to = "stage", values_to = "score") %>%
  mutate(stage = if_else(str_detect(stage, "Pre"), "Pre-Workshop", "Post-Workshop"),
         stage = factor(stage, levels = c("Pre-Workshop", "Post-Workshop")))

fig1 <- ggplot(p1_data, aes(x = stage, y = score, group = participant_id)) +
  geom_line(color = "#0284c7", alpha = 0.65, linewidth = 1.1, position = position_jitter(width = 0.03, height = 0.05, seed = 42)) +
  geom_point(aes(color = stage), size = 3.5, position = position_jitter(width = 0.03, height = 0.05, seed = 42)) +
  stat_summary(aes(group = 1), fun = mean, geom = "line", color = "#b91c1c", linewidth = 1.5, linetype = "dashed") +
  stat_summary(aes(group = 1), fun = mean, geom = "point", color = "#b91c1c", size = 4.5, shape = 18) +
  scale_color_manual(values = c("Pre-Workshop" = "#64748b", "Post-Workshop" = "#1e3a8a")) +
  scale_y_continuous(breaks = 0:5, limits = c(-0.2, 5.2)) +
  labs(
    title = sprintf("A. Paired Score Changes Across Matched Cohort (N = %d)", N_MATCHED),
    subtitle = "Five-item historical mechanism score (Q1, Q2, Q4, Q6, Q8); Red dashed line = Cohort Mean",
    x = NULL,
    y = "Core Mechanistic Score (0 to 5)"
  ) +
  theme_minimal(base_size = 12) +
  theme(legend.position = "none", panel.grid.minor = element_blank(),
        plot.title = element_text(face = "bold", color = "#1e3a8a"))

fig2_data <- mcq_long %>%
  filter(matched_pair) %>%
  count(item_label, stage, state) %>%
  group_by(item_label, stage) %>%
  mutate(pct = n / sum(n))

fig2 <- ggplot(fig2_data, aes(x = stage, y = pct, fill = state)) +
  geom_col(width = 0.65, color = "white") +
  facet_wrap(~ item_label, ncol = 3) +
  scale_y_continuous(labels = percent_format()) +
  scale_fill_manual(
    name = "Response category:",
    values = c("Other response" = "#ef4444", "Not sure/blank" = "#cbd5e1", "Keyed correct" = "#16a34a")
  ) +
  labs(
    title = sprintf("B. Item Response-Category Changes Across 9 Questions (N = %d)", N_MATCHED),
    subtitle = "Red = Other response, Grey = Not sure/blank, Green = Keyed correct",
    x = NULL,
    y = "Percentage of Matched Cohort"
  ) +
  theme_minimal(base_size = 11) +
  theme(legend.position = "bottom", strip.text = element_text(face = "bold"),
        plot.title = element_text(face = "bold", color = "#1e3a8a"))

combined_fig <- fig1 / fig2 + plot_layout(heights = c(1, 1.8))

combined_fig
ggsave("Figure1_Workshop_Learning_Outcomes_matched.png", combined_fig, width = 10, height = 11, dpi = 300)
ggsave("Figure1_Workshop_Learning_Outcomes_matched.pdf", combined_fig, width = 10, height = 11)

# --- FIGURE 2: Specific Distractor Migration on Key Items (Q1, Q4, Q8) ---
distractor_focus <- mcq_long %>%
  filter(matched_pair, item %in% c("q1", "q4", "q8")) %>%
  mutate(
    choice_meaning = case_when(
      item == "q1" & response == "A" ~ "A: Database lookup",
      item == "q1" & response == "B" ~ "B: Next-piece scoring (Correct)",
      item == "q1" & response == "C" ~ "C: Random selection",
      item == "q1" & response == "E" ~ "E: Not sure",
      item == "q4" & response == "A" ~ "A: Adjust saved weights",
      item == "q4" & response == "B" ~ "B: Mix visible values (Correct)",
      item == "q4" & response == "D" ~ "D: Check factual truth",
      item == "q4" & response == "E" ~ "E: Not sure",
      item == "q8" & response == "A" ~ "A: Next-piece probability (Correct)",
      item == "q8" & response == "B" ~ "B: Factual truth",
      item == "q8" & response == "C" ~ "C: Training consensus",
      item == "q8" & response == "D" ~ "D: Model agreement",
      item == "q8" & response == "E" ~ "E: Not sure",
      TRUE ~ paste0(response, ": Other")
    )
  ) %>%
  count(item_label, stage, choice_meaning)

fig3 <- ggplot(distractor_focus, aes(x = stage, y = n, fill = choice_meaning)) +
  geom_col(position = "stack", width = 0.55, color = "white") +
  facet_wrap(~ item_label, scales = "free_y") +
  scale_y_continuous(breaks = 0:N_MATCHED) +
  labs(
    title = sprintf("Granular Distractor Migration on Key Mechanistic Questions (N = %d)", N_MATCHED),
    subtitle = "Response distributions for selected mechanism questions; no cause of a response is inferred",
    x = NULL,
    y = sprintf("Number of participants (out of %d)", N_MATCHED),
    fill = "Selected Option"
  ) +
  theme_minimal(base_size = 11) +
  theme(legend.position = "right", legend.direction = "vertical",
        strip.text = element_text(face = "bold"),
        plot.title = element_text(face = "bold", color = "#1e3a8a"))
fig3
ggsave("Figure2_Distractor_Migration_Analysis_matched.png", fig3, width = 10, height = 6.5, dpi = 300)
ggsave("Figure2_Distractor_Migration_Analysis_matched.pdf", fig3, width = 10, height = 6.5)

message(sprintf("All analyses for N = %d complete!", N_MATCHED))

write_csv(tibble(before_records=N_BASELINE,after_records=N_POST,complete_pairs=N_MATCHED,unmatched_before=N_BASELINE-N_MATCHED),"cohort-summary.csv")
