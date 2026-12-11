# Portuguese version of the RQ2 figure (Figura 1 of the thesis), same data and layout as figura_qp2.R.
#   Rscript figura_qp2_pt.R ../results ../results/pt/qp2_forest_pt.pdf
suppressPackageStartupMessages({library(data.table); library(ggplot2)})
args <- commandArgs(trailingOnly = TRUE); SAIDA <- args[1]; FIG <- args[2]
u <- fread(file.path(SAIDA, "qp2_univariado.csv"))
a <- fread(file.path(SAIDA, "qp2_ajustado.csv"))[grepl("^s_", termo)]
a[, smell := sub("^s_", "", termo)]
nome <- function(s) tools::toTitleCase(gsub("_", " ", s))
u2 <- u[, .(smell, grupo, OR, lo = IC95_inf, hi = IC95_sup, p = p_holm, modelo = "Modelo por smell")]
a2 <- merge(a[, .(smell, OR, lo = IC95_inf, hi = IC95_sup, p = p_holm)], u[, .(smell, grupo)], by = "smell")
a2[, modelo := "Modelo conjunto (+ tamanho, churn)"]
x <- rbind(u2, a2)
u2[, pos := frank(OR, ties.method = "first"), by = grupo]          # order by unadjusted OR
x <- merge(x, u2[, .(smell, pos)], by = "smell")
x[, painel := factor(ifelse(grupo == "design", "Design", "Implementa\u00e7\u00e3o"), levels = c("Implementa\u00e7\u00e3o", "Design"))]
x[, modelo := factor(modelo, levels = c("Modelo por smell", "Modelo conjunto (+ tamanho, churn)"))]
x[, sig := factor(ifelse(p < 0.05, "p ajustado (Holm) < 0,05", "n\u00e3o significativo"),
                  levels = c("p ajustado (Holm) < 0,05", "n\u00e3o significativo"))]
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
  camada("Modelo por smell", 0.17) + camada("Modelo conjunto (+ tamanho, churn)", -0.17) +
  scale_shape_manual(values = c("Modelo por smell" = 21, "Modelo conjunto (+ tamanho, churn)" = 24), name = NULL, drop = FALSE) +
  scale_fill_manual(values = c("p ajustado (Holm) < 0,05" = "black", "n\u00e3o significativo" = "white"), name = NULL, drop = FALSE) +
  scale_x_log10(breaks = c(0.5, 1, 2, 4, 8), labels = c("0,5", "1", "2", "4", "8")) +
  labs(x = "Raz\u00e3o de chances de buggy (escala log, IC 95%)", y = NULL) +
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
