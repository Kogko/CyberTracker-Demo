import { useEffect, useState } from "react";
import {
    Box, Typography, Grid, Chip, Stack,
    Skeleton, Divider,
} from "@mui/material";
import ReactECharts from "echarts-for-react";
import { getDashboard } from "../api/client";

interface DashboardData {
    total_articles: number;
    pending_count: number;
    done_count: number;
    irrelevant_count: number;
    plant_related_count: number;
    severity_buckets: Record<string, number>;
    severity_chart: Record<string, number>;
    this_week_count: number;
    last_week_count: number;
    this_month_count: number;
    week_change_pct: number;
    week_start: string;
    month_start: string;
    plant_this_week: number;
    critical_high_this_week: number;
    trend_days: { label: string; count: number; percent: number }[];
    source_weekly: { source__name: string; count: number }[];
    category_weekly: { key: string; label: string; count: number }[];
    top_risk_articles: any[];
    queue_articles: any[];
    ai_summary: string;
}

/* ── Elegent-style card wrapper ── */
const ECard = ({ children, sx }: { children: React.ReactNode; sx?: object }) => (
    <Box sx={{
        bgcolor: "common.white",
        borderRadius: 5,
        boxShadow: "0px 4px 18px rgba(0,0,0,0.06)",
        overflow: "hidden",
        ...sx,
    }}>
        {children}
    </Box>
);

/* ── Stat Info Card (Elegent SaleInfo style) ── */
const StatInfoCard = ({ emoji, title, value, subtext, accentColor }: {
    emoji: string; title: string; value: number | string; subtext: string; accentColor: string;
}) => (
    <ECard sx={{ flex: "1 1 0%", minWidth: 0 }}>
        <Stack direction="row" alignItems="center" gap={2} sx={{ p: 2.5 }}>
            <Box sx={{
                width: 52, height: 52, borderRadius: 3,
                bgcolor: `${accentColor}18`,
                display: "flex", alignItems: "center", justifyContent: "center",
                fontSize: 24, flexShrink: 0,
            }}>
                {emoji}
            </Box>
            <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography variant="body2" color="text.secondary" noWrap>{title}</Typography>
                <Typography variant="h4" fontWeight={700} color="text.primary" sx={{ lineHeight: 1.2 }}>
                    {value}
                </Typography>
                <Typography variant="caption" color="text.disabled">{subtext}</Typography>
            </Box>
        </Stack>
    </ECard>
);

export default function Dashboard() {
    const [data, setData] = useState<DashboardData | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        getDashboard()
            .then((r) => setData(r.data))
            .catch(console.error)
            .finally(() => setLoading(false));
    }, []);

    if (loading) {
        return (
            <Box>
                <Skeleton variant="text" width={300} height={40} />
                <Stack direction={{ xs: "column", sm: "row" }} gap={3} sx={{ mt: 2 }}>
                    {[1, 2, 3, 4].map((i) => (
                        <Skeleton key={i} variant="rounded" height={100} sx={{ flex: 1, borderRadius: 5 }} />
                    ))}
                </Stack>
                <Stack direction={{ xs: "column", md: "row" }} gap={3} sx={{ mt: 3 }}>
                    <Skeleton variant="rounded" height={380} sx={{ flex: 2, borderRadius: 5 }} />
                    <Skeleton variant="rounded" height={380} sx={{ flex: 1, borderRadius: 5 }} />
                </Stack>
            </Box>
        );
    }

    if (!data) return <Typography>Failed to load dashboard</Typography>;

    const criticalAlerts = (data.severity_buckets.critical || 0) + (data.severity_buckets.high || 0);

    /* ── Elegent-style trend chart (smooth line, thick) ── */
    const trendOption = {
        tooltip: { trigger: "axis" as const },
        xAxis: {
            type: "category" as const,
            data: data.trend_days.map((d: any) => d.label),
            axisLabel: { fontSize: 10, interval: 4 },
            axisLine: { show: false },
            axisTick: { show: false },
        },
        yAxis: {
            type: "value" as const,
            axisLabel: { fontSize: 10 },
            splitLine: { lineStyle: { type: "dashed" as const, color: "#F0F0F0" } },
        },
        series: [
            {
                data: data.trend_days.map((d: any) => d.count),
                type: "line" as const,
                smooth: true,
                lineStyle: { width: 4, color: "#FF8E29" },
                areaStyle: {
                    color: {
                        type: "linear", x: 0, y: 0, x2: 0, y2: 1,
                        colorStops: [
                            { offset: 0, color: "rgba(255,142,41,0.25)" },
                            { offset: 1, color: "rgba(255,142,41,0.02)" },
                        ],
                    },
                },
                symbol: "circle",
                symbolSize: 6,
                itemStyle: { color: "#FF8E29" },
            },
        ],
        grid: { left: 40, right: 20, top: 20, bottom: 30 },
    };

    const riskColors: Record<string, string> = { Critical: "#F54F5F", High: "#FF8E29", Medium: "#67CADF", Low: "#27D095", "ยังไม่จัดระดับ": "#B0B3B8" };

    /* ── Severity donut (Elegent WebsiteVisitors style) ── */
    const allSeverityData = [
        { value: data.severity_buckets.critical || 0, name: "Critical" },
        { value: data.severity_buckets.high || 0, name: "High" },
        { value: data.severity_buckets.medium || 0, name: "Medium" },
        { value: data.severity_buckets.low || 0, name: "Low" },
        { value: data.severity_buckets.unclassified || 0, name: "ยังไม่จัดระดับ" },
    ];
    const severityData = allSeverityData.filter((d) => d.value > 0);
    const severityChartColors = severityData.map((d) => riskColors[d.name] || "#B0B3B8");

    const donutOption = {
        tooltip: { trigger: "item" as const },
        color: severityChartColors,
        series: [
            {
                type: "pie" as const,
                radius: ["55%", "80%"],
                avoidLabelOverlap: false,
                label: {
                    show: true,
                    position: "center" as const,
                    formatter: `{a|${data.total_articles}}\n{b|ข่าวทั้งหมด}`,
                    rich: {
                        a: { fontSize: 26, fontWeight: "bold" as const, color: "#050F24", lineHeight: 36 },
                        b: { fontSize: 11, color: "#9B9FA7", padding: [2, 0, 0, 0] },
                    },
                },
                data: severityData,
                itemStyle: { borderRadius: 4, borderColor: "#fff", borderWidth: 2 },
            },
        ],
    };

    return (
        <Box>
            {/* Header */}
            <Box sx={{ mb: 3 }}>
                <Typography variant="h5" fontWeight={700} sx={{ fontSize: { xs: "1.2rem", sm: "1.5rem" } }}>
                    Security Operations
                </Typography>
                <Typography variant="body2" color="text.secondary">
                    ภาพรวมสถานะข่าวภัยคุกคามไซเบอร์
                </Typography>
            </Box>

            {/* ── Stat Cards Row (Elegent SaleInfoCards style) ── */}
            <Stack direction={{ xs: "column", sm: "row" }} gap={3} sx={{ mb: 3 }}>
                <StatInfoCard emoji="🚨" title="Critical Alerts" value={criticalAlerts} subtext="Critical + High severity" accentColor="#F54F5F" />
                <StatInfoCard emoji="⏳" title="Pending Review" value={data.pending_count} subtext="รายการที่ยังไม่รีวิว" accentColor="#FF8E29" />
                <StatInfoCard emoji="🏭" title="Factory Related" value={data.plant_related_count} subtext="ควรให้ทีม IT ตรวจสอบ" accentColor="#67CADF" />
                <StatInfoCard emoji="✅" title="Total Resolved" value={data.done_count} subtext="เหตุการณ์ที่แก้ไขแล้ว" accentColor="#27D095" />
            </Stack>

            {/* ── Weekly Stats Row ── */}
            <Stack direction={{ xs: "column", sm: "row" }} gap={3} sx={{ mb: 3 }}>
                <ECard sx={{ flex: 1 }}>
                    <Stack sx={{ p: 2.5 }}>
                        <Typography variant="body2" color="text.secondary">📅 สัปดาห์นี้</Typography>
                        <Typography variant="h4" fontWeight={700} color="primary.main">{data.this_week_count}</Typography>
                        <Typography variant="caption" color="text.disabled">ข่าวตั้งแต่ {data.week_start}</Typography>
                    </Stack>
                </ECard>
                <ECard sx={{ flex: 1 }}>
                    <Stack sx={{ p: 2.5 }}>
                        <Typography variant="body2" color="text.secondary">📊 เทียบสัปดาห์ก่อน</Typography>
                        <Typography variant="h4" fontWeight={700} color={data.week_change_pct > 0 ? "error.main" : "success.main"}>
                            {data.week_change_pct > 0 ? "▲" : "▼"} {data.week_change_pct}%
                        </Typography>
                        <Typography variant="caption" color="text.disabled">สัปดาห์ก่อน {data.last_week_count} ข่าว</Typography>
                    </Stack>
                </ECard>
                <ECard sx={{ flex: 1 }}>
                    <Stack sx={{ p: 2.5 }}>
                        <Typography variant="body2" color="text.secondary">📆 เดือนนี้</Typography>
                        <Typography variant="h4" fontWeight={700} color="info.main">{data.this_month_count}</Typography>
                        <Typography variant="caption" color="text.disabled">ตั้งแต่ {data.month_start}</Typography>
                    </Stack>
                </ECard>
                <ECard sx={{ flex: 1 }}>
                    <Stack sx={{ p: 2.5 }}>
                        <Typography variant="body2" color="text.secondary">🏭 Critical+High</Typography>
                        <Typography variant="h4" fontWeight={700} color="warning.main">{data.critical_high_this_week}</Typography>
                        <Typography variant="caption" color="text.disabled">ข่าวร้ายแรงสัปดาห์นี้</Typography>
                    </Stack>
                </ECard>
            </Stack>

            {/* ── Charts Row (Elegent Revenue + WebsiteVisitors layout) ── */}
            <Grid container spacing={3} sx={{ mb: 3 }}>
                <Grid size={{ xs: 12, md: 8 }}>
                    <ECard sx={{ height: "100%", minHeight: 420 }}>
                        <Stack sx={{ height: "100%" }}>
                            <Typography variant="subtitle1" fontWeight={600} color="text.primary" sx={{ p: 2.5, pb: 0 }}>
                                Threat Trend (30 Days)
                            </Typography>
                            <Box sx={{ flex: 1, px: 1 }}>
                                <ReactECharts option={trendOption} style={{ height: "100%", minHeight: 340 }} />
                            </Box>
                        </Stack>
                    </ECard>
                </Grid>
                <Grid size={{ xs: 12, md: 4 }}>
                    <ECard sx={{ height: "100%" }}>
                        <Typography variant="subtitle1" fontWeight={600} color="text.primary" sx={{ p: 2.5, pb: 0 }}>
                            Threat Distribution
                        </Typography>
                        <Box sx={{ display: "flex", justifyContent: "center" }}>
                            <ReactECharts option={donutOption} style={{ height: 200, width: 200 }} />
                        </Box>
                        <Stack spacing={1} divider={<Divider />} sx={{ px: 2.5, pb: 2.5 }}>
                            {severityData.map((item) => (
                                <Stack key={item.name} direction="row" alignItems="center" gap={1}>
                                    <Box sx={{ width: 10, height: 10, borderRadius: 400, bgcolor: riskColors[item.name] || "#B0B3B8" }} />
                                    <Typography variant="body2" color="text.secondary" sx={{ flex: 1 }}>{item.name}</Typography>
                                    <Typography variant="body2" fontWeight={600} color="text.primary">{item.value}</Typography>
                                </Stack>
                            ))}
                        </Stack>
                    </ECard>
                </Grid>
            </Grid>

            {/* ── AI Summary ── */}
            {data.ai_summary && (
                <ECard sx={{ mb: 3, borderLeft: "4px solid #FF8E29" }}>
                    <Stack sx={{ p: 2.5 }}>
                        <Typography variant="subtitle1" fontWeight={600} gutterBottom>⭐ AI Insights</Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.8 }}>
                            {data.ai_summary}
                        </Typography>
                    </Stack>
                </ECard>
            )}

            {/* ── Bottom Row (Elegent TopSellingProduct + NewCustomers style) ── */}
            <Grid container spacing={3}>
                <Grid size={{ xs: 12, lg: 8 }}>
                    <ECard>
                        <Typography variant="subtitle1" fontWeight={600} color="text.primary" sx={{ p: 2.5, pb: 1 }}>
                            🛡 AI Risk Ranking
                        </Typography>
                        {data.top_risk_articles.slice(0, 6).map((a: any, i: number) => (
                            <Stack
                                key={a.id}
                                direction="row"
                                alignItems="center"
                                gap={1.5}
                                sx={{
                                    px: 2.5, py: 1.25,
                                    borderBottom: i < 5 ? "1px solid #F0F0F0" : "none",
                                    "&:hover": { bgcolor: "#FAFAFA" },
                                    transition: "background 0.2s",
                                }}
                            >
                                <Chip
                                    label={i + 1}
                                    size="small"
                                    sx={{
                                        fontWeight: 700, minWidth: 28, height: 28,
                                        bgcolor: i < 3 ? "#FFF0E5" : "#F5F5F5",
                                        color: i < 3 ? "#FF8E29" : "text.secondary",
                                    }}
                                />
                                <Box sx={{ flex: 1, minWidth: 0 }}>
                                    <Typography variant="body2" noWrap fontWeight={500}>{a.title}</Typography>
                                    <Typography variant="caption" color="text.disabled">{a.source_name}</Typography>
                                </Box>
                                <Box sx={{
                                    px: 1.5, py: 0.25, borderRadius: 2,
                                    border: `1px solid ${riskColors[a.risk_level] || "#ccc"}`,
                                    color: riskColors[a.risk_level] || "text.secondary",
                                    fontSize: "0.7rem", fontWeight: 600, whiteSpace: "nowrap",
                                }}>
                                    {a.risk_level || "Unknown"}
                                </Box>
                            </Stack>
                        ))}
                        <Box sx={{ pb: 1 }} />
                    </ECard>
                </Grid>
                <Grid size={{ xs: 12, lg: 4 }}>
                    <ECard sx={{ height: "100%" }}>
                        <Typography variant="subtitle1" fontWeight={600} color="text.primary" sx={{ p: 2.5, pb: 1 }}>
                            📰 แหล่งข่าวสัปดาห์นี้
                        </Typography>
                        <Stack spacing={0} sx={{ px: 2.5, pb: 2 }}>
                            {data.source_weekly.map((s: any, i: number) => (
                                <Stack
                                    key={s.source__name}
                                    direction="row"
                                    justifyContent="space-between"
                                    alignItems="center"
                                    sx={{
                                        py: 1.25,
                                        borderBottom: i < data.source_weekly.length - 1 ? "1px solid #F0F0F0" : "none",
                                    }}
                                >
                                    <Typography variant="body2" color="text.secondary">{s.source__name}</Typography>
                                    <Chip
                                        label={s.count}
                                        size="small"
                                        sx={{
                                            fontWeight: 600, minWidth: 32,
                                            bgcolor: "#F0F4FF", color: "#3b82f6",
                                        }}
                                    />
                                </Stack>
                            ))}
                            {data.source_weekly.length === 0 && (
                                <Typography variant="body2" color="text.disabled" textAlign="center" py={3}>
                                    ยังไม่มีข่าวในสัปดาห์นี้
                                </Typography>
                            )}
                        </Stack>
                    </ECard>
                </Grid>
            </Grid>
        </Box>
    );
}
