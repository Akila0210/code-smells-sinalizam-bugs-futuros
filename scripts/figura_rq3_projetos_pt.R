# Portuguese version of the figure of project level OR of smelly (Figura 2 of the thesis), same model as figura_rq3_projetos.R.
#   Rscript figura_rq3_projetos_pt.R ../data ../results/pt/rq3_projects_pt.pdf ../results/pt/rs_or_por_projeto_ic.csv
suppressPackageStartupMessages({ library(data.table); library(lme4); library(ggplot2) })
args <- commandArgs(trailingOnly = TRUE)
d <- fread(file.path(args[1], "dataset_arquivos.csv"), na.strings = "")[incluido == 1 & dpy_erro == "nenhum"]
zlog <- function(x) { y <- log1p(x); (y - mean(y)) / sd(y) }
d[, `:=`(repo = factor(repo), z_loc = zlog(loc_T), z_churn = zlog(churn_24m_antes_T))]
m <- glmer(buggy ~ smelly_gt10 + z_loc + z_churn + (1 + smelly_gt10 | repo), data = d, family = binomial,
           control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
be <- fixef(m)["smelly_gt10"]; sdv <- attr(VarCorr(m)$repo, "stddev")["smelly_gt10"]
re <- ranef(m, condVar = TRUE)$repo; pv <- attr(re, "postVar")
k <- which(colnames(re) == "smelly_gt10")
x <- data.table(repo = rownames(re), est = be + re[, k], se = sqrt(pv[k, k, ]))
x[, `:=`(OR = exp(est), lo = exp(est - 1.96 * se), hi = exp(est + 1.96 * se))]
x <- x[order(OR)]; x[, pos := .I]
fwrite(x, args[3])
g <- ggplot(x, aes(y = pos)) +
  annotate("rect", xmin = exp(be - 1.96 * sdv), xmax = exp(be + 1.96 * sdv), ymin = -Inf, ymax = Inf, fill = "grey88") +
  geom_vline(xintercept = 1, linewidth = 0.3, colour = "grey30") +
  geom_vline(xintercept = exp(be), linewidth = 0.35, linetype = "dashed") +
  geom_segment(aes(x = lo, xend = hi, yend = pos), linewidth = 0.25, colour = "grey40") +
  geom_point(aes(x = OR), size = 0.8) +
  scale_x_log10(breaks = c(0.25, 0.5, 1, 2, 4), labels = c("0,25", "0,5", "1", "2", "4")) +
  labs(x = "OR de smelly em cada projeto (escala log)", y = "Projetos, ordenados pela OR") +
  theme_minimal(base_size = 8, base_family = "Times") +
  theme(axis.text.y = element_blank(), panel.grid.major.y = element_blank(), panel.grid.minor = element_blank(),
        plot.margin = margin(2, 4, 2, 2))
ggsave(args[2], g, width = 3.45, height = 2.2, device = cairo_pdf)
cat("mean OR", exp(be), "sd", sdv, "below 1:", sum(x$OR < 1), "CI excludes 1 above:", sum(x$lo > 1), "below:", sum(x$hi < 1), "\n")
