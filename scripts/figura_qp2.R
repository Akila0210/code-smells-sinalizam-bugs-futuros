# Fig. 1 of the paper (RQ2), OR of each smell in the per smell models and in the joint model with LOC and churn.
#   Rscript figura_qp2.R ../results ../results/qp2_forest.pdf
suppressPackageStartupMessages({library(data.table); library(ggplot2)})
args <- commandArgs(trailingOnly = TRUE); SAIDA <- args[1]; FIG <- args[2]
u <- fread(file.path(SAIDA, "qp2_univariado.csv"))
a <- fread(file.path(SAIDA, "qp2_ajustado.csv"))[grepl("^s_", termo)]
a[, smell := sub("^s_", "", termo)]
nome <- function(s) tools::toTitleCase(gsub("_", " ", s))
u2 <- u[, .(smell, grupo, OR, lo = IC95_inf, hi = IC95_sup, p = p_holm, modelo = "Per-smell model")]
a2 <- merge(a[, .(smell, OR, lo = IC95_inf, hi = IC95_sup, p = p_holm)], u[, .(smell, grupo)], by = "smell")
a2[, modelo := "Joint model (+ size, churn)"]
x <- rbind(u2, a2)
u2[, pos := frank(OR, ties.method = "first"), by = grupo]          # order by unadjusted OR
x <- merge(x, u2[, .(smell, pos)], by = "smell")
x[, painel := factor(ifelse(grupo == "design", "Design", "Implementation"), levels = c("Implementation", "Design"))]
x[, modelo := factor(modelo, levels = c("Per-smell model", "Joint model (+ size, churn)"))]
x[, sig := factor(ifelse(p < 0.05, "Holm-adjusted p < 0.05", "not significant"),
                  levels = c("Holm-adjusted p < 0.05", "not significant"))]
x[, rotulo := factor(nome(smell), levels = nome(u2[order(grupo, pos), smell]))]
camada <- function(m, dy) {
  xx <- x[modelo == m]
  list(geom_segment(data = xx, aes(x = lo, xend = hi, y = rotulo, yend = rotulo), linewidth = 0.35,
                    colour = "grey25", position = position_nudge(y = dy)),
       geom_point(data = xx, aes(x = OR, y = rotulo, shape = modelo, fill = sig), size = 1.7, stroke = 0.4,
                  colour = "black", position = position_nudge(y = dy)))
}
g <- ggplot() +
  geom_vline(xintercept = 1, linewidth = 0.3, colour = "grey40") +
  camada("Per-smell model", 0.17) + camada("Joint model (+ size, churn)", -0.17) +
  scale_shape_manual(values = c("Per-smell model" = 21, "Joint model (+ size, churn)" = 24), name = NULL, drop = FALSE) +
  scale_fill_manual(values = c("Holm-adjusted p < 0.05" = "black", "not significant" = "white"), name = NULL, drop = FALSE) +
  scale_x_log10(breaks = c(0.5, 1, 2, 4, 8), labels = c("0.5", "1", "2", "4", "8")) +
  labs(x = "Odds ratio for buggy (log scale, 95% CI)", y = NULL) +
  guides(fill = guide_legend(override.aes = list(shape = 21), order = 2),
         shape = guide_legend(override.aes = list(fill = "grey60"), order = 1)) +
  facet_grid(painel ~ ., scales = "free_y", space = "free_y") +
  theme_minimal(base_size = 7.5, base_family = "Times") +
  theme(legend.position = "bottom", legend.box = "vertical", legend.margin = margin(0, 0, 0, 0),
        legend.spacing.y = unit(0, "pt"), legend.key.size = unit(8, "pt"),
        panel.grid.minor = element_blank(), panel.grid.major.y = element_blank(),
        axis.text.y = element_text(colour = "black"),
        strip.text.y = element_text(angle = -90, face = "bold"), panel.spacing.y = unit(5, "pt"),
        plot.margin = margin(2, 4, 2, 2))
ggsave(FIG, g, width = 3.45, height = 3.35, device = cairo_pdf)
