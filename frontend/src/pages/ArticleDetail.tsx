import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
    Box, Card, CardContent, Typography, Chip, Stack, Button,
    Skeleton, Link, TextField, Select, MenuItem, FormControl,
    InputLabel, Checkbox, FormControlLabel, Alert, Snackbar,
} from "@mui/material";
import ArrowBackIcon from "@mui/icons-material/ArrowBack";
import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import SaveIcon from "@mui/icons-material/Save";
import { getArticle, getSystems, saveArticleReview } from "../api/client";

interface ArticleDetail {
    id: number;
    title: string;
    url: string;
    summary: string;
    content: string;
    severity: string;
    cve_id: string;
    cvss_score: string;
    category: string;
    affected_products: string;
    risk_level: string;
    risk_score: number;
    ai_analysis: string;
    source: { name: string; url: string } | null;
    systems: { id: number; name: string }[];
    groups: { id: number; name: string; color: string }[];
    review: { id: number; status: string; reviewer_name: string; action_note: string; is_related_to_plant?: boolean } | null;
    published_at: string;
    created_at: string;
}

interface SystemItem { id: number; name: string; description: string }

const riskColors: Record<string, "error" | "warning" | "info" | "success" | "default"> = {
    Critical: "error", High: "warning", Medium: "info", Low: "success",
};

export default function ArticleDetailPage() {
    const { id } = useParams<{ id: string }>();
    const navigate = useNavigate();
    const [article, setArticle] = useState<ArticleDetail | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    // Review form state
    const [reviewerName, setReviewerName] = useState("");
    const [reviewStatus, setReviewStatus] = useState("pending");
    const [isPlant, setIsPlant] = useState(false);
    const [actionNote, setActionNote] = useState("");
    const [selectedSystems, setSelectedSystems] = useState<number[]>([]);
    const [allSystems, setAllSystems] = useState<SystemItem[]>([]);
    const [saving, setSaving] = useState(false);
    const [snackbar, setSnackbar] = useState({ open: false, message: "", severity: "success" as "success" | "error" });

    useEffect(() => {
        if (!id) return;
        setLoading(true);
        setError("");

        Promise.all([
            getArticle(parseInt(id)),
            getSystems(),
        ])
            .then(([articleRes, systemsRes]) => {
                const a = articleRes.data;
                setArticle(a);

                // Populate review form with existing data
                if (a.review) {
                    setReviewerName(a.review.reviewer_name || "");
                    setReviewStatus(a.review.status || "pending");
                    setIsPlant(a.review.is_related_to_plant || false);
                    setActionNote(a.review.action_note || "");
                }
                setSelectedSystems(a.systems?.map((s: any) => s.id) || []);
                setAllSystems(systemsRes.data || []);
            })
            .catch((e) => {
                const status = e?.response?.status;
                if (status === 404) setError("ไม่พบข่าวนี้");
                else if (status === 403) setError("กรุณาเข้าสู่ระบบก่อน");
                else setError("ไม่สามารถโหลดข้อมูลได้ กรุณาลองใหม่");
            })
            .finally(() => setLoading(false));
    }, [id]);

    const handleSaveReview = async () => {
        if (!id) return;
        setSaving(true);
        try {
            await saveArticleReview(parseInt(id), {
                reviewer_name: reviewerName,
                status: reviewStatus,
                is_related_to_plant: isPlant,
                action_note: actionNote,
                system_ids: selectedSystems,
            });
            setSnackbar({ open: true, message: "บันทึกการตรวจสอบเรียบร้อย", severity: "success" });
            // Redirect back to articles list after short delay
            setTimeout(() => {
                navigate("/articles");
            }, 800);
        } catch {
            setSnackbar({ open: true, message: "เกิดข้อผิดพลาดในการบันทึก", severity: "error" });
        } finally {
            setSaving(false);
        }
    };

    // Mark as irrelevant shortcut
    const handleMarkIrrelevant = async () => {
        if (!id) return;
        setSaving(true);
        try {
            await saveArticleReview(parseInt(id), {
                reviewer_name: reviewerName || "ระบบ",
                status: "irrelevant",
                is_related_to_plant: false,
                action_note: actionNote || "ไม่เกี่ยวข้อง",
                system_ids: [],
            });
            setSnackbar({ open: true, message: "บันทึกเป็นไม่เกี่ยวข้องเรียบร้อย", severity: "success" });
            setTimeout(() => {
                navigate("/irrelevant");
            }, 800);
        } catch {
            setSnackbar({ open: true, message: "เกิดข้อผิดพลาดในการบันทึก", severity: "error" });
        } finally {
            setSaving(false);
        }
    };

    const toggleSystem = (sysId: number) => {
        setSelectedSystems((prev) =>
            prev.includes(sysId) ? prev.filter((id) => id !== sysId) : [...prev, sysId]
        );
    };

    if (loading) {
        return (
            <Box>
                <Skeleton variant="text" width={400} height={36} />
                <Skeleton variant="rounded" height={300} sx={{ mt: 2 }} />
            </Box>
        );
    }

    if (error || !article) return (
        <Box sx={{ textAlign: "center", py: 6 }}>
            <Typography variant="h6" color="text.secondary">{error || "ไม่พบข่าวนี้"}</Typography>
            <Button variant="outlined" onClick={() => navigate(-1)} sx={{ mt: 2 }}>กลับ</Button>
        </Box>
    );

    const statusMap: Record<string, { label: string; color: "success" | "warning" | "default" }> = {
        done: { label: "ดำเนินการแล้ว", color: "success" },
        in_progress: { label: "กำลังดำเนินการ", color: "warning" },
        pending: { label: "รอดำเนินการ", color: "default" },
    };

    // Form is locked unless "เกี่ยวข้อง" checkbox is checked
    const formDisabled = !isPlant;

    return (
        <Box>
            <Button startIcon={<ArrowBackIcon />} onClick={() => navigate(-1)} sx={{ mb: 2 }}>
                กลับ
            </Button>

            {/* Header Card */}
            <Card sx={{ mb: 2 }}>
                <CardContent>
                    <Typography variant="h5" gutterBottom>{article.title}</Typography>
                    <Stack direction="row" spacing={1} flexWrap="wrap" sx={{ mb: 1.5 }}>
                        {article.risk_level && (
                            <Chip label={article.risk_level} color={riskColors[article.risk_level] || "default"} size="small" />
                        )}
                        {article.severity && <Chip label={article.severity} variant="outlined" size="small" />}
                        {article.cve_id && <Chip label={article.cve_id} variant="outlined" size="small" color="info" />}
                        {article.category && article.category !== "unknown" && (
                            <Chip label={article.category} variant="outlined" size="small" />
                        )}
                        {article.review && (
                            <Chip
                                label={statusMap[article.review.status]?.label || article.review.status}
                                color={statusMap[article.review.status]?.color || "default"}
                                size="small"
                            />
                        )}
                    </Stack>
                    <Stack direction="row" spacing={2} alignItems="center">
                        <Typography variant="caption" color="text.secondary">
                            📅 {article.published_at?.slice(0, 16) || article.created_at?.slice(0, 16)}
                        </Typography>
                        {article.source && (
                            <Typography variant="caption" color="text.secondary">📰 {article.source.name}</Typography>
                        )}
                        {article.cvss_score && (
                            <Typography variant="caption" color="text.secondary">⚡ CVSS: {article.cvss_score}</Typography>
                        )}
                        {article.url && (
                            <Link href={article.url} target="_blank" rel="noopener" sx={{ fontSize: "0.75rem" }}>
                                ดูต้นฉบับ <OpenInNewIcon sx={{ fontSize: 12 }} />
                            </Link>
                        )}
                    </Stack>
                </CardContent>
            </Card>

            {/* Summary */}
            {article.summary && (
                <Card sx={{ mb: 2 }}>
                    <CardContent>
                        <Typography variant="subtitle2" gutterBottom>📝 สรุป</Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.8 }}>
                            {article.summary}
                        </Typography>
                    </CardContent>
                </Card>
            )}

            {/* AI Analysis */}
            {article.ai_analysis && (
                <Card sx={{ mb: 2, borderLeft: "3px solid #FF8E29" }}>
                    <CardContent>
                        <Typography variant="subtitle2" gutterBottom>🤖 AI Analysis</Typography>
                        <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.8 }}>
                            {article.ai_analysis}
                        </Typography>
                    </CardContent>
                </Card>
            )}

            {/* Affected Products */}
            {article.affected_products && (
                <Card sx={{ mb: 2 }}>
                    <CardContent>
                        <Typography variant="subtitle2" gutterBottom>💻 Affected Products</Typography>
                        <Typography variant="body2" color="text.secondary">{article.affected_products}</Typography>
                    </CardContent>
                </Card>
            )}

            {/* Groups */}
            {article.groups.length > 0 && (
                <Card sx={{ mb: 2 }}>
                    <CardContent>
                        <Typography variant="subtitle2" gutterBottom>🏷️ กลุ่ม</Typography>
                        <Stack direction="row" spacing={0.5} flexWrap="wrap">
                            {article.groups.map((g) => (
                                <Chip key={g.id} label={g.name} size="small" sx={{ borderLeft: `3px solid ${g.color}` }} />
                            ))}
                        </Stack>
                    </CardContent>
                </Card>
            )}

            {/* ── Review Form ── */}
            <Card sx={{ mb: 2, border: "2px solid #FF8E29" }}>
                <CardContent>
                    <Typography variant="subtitle1" gutterBottom sx={{ fontWeight: 700 }}>
                        ✏️ บันทึกการตรวจสอบ
                    </Typography>

                    <Stack spacing={2} sx={{ mt: 1 }}>
                        {/* Plant Related — THIS UNLOCKS THE FORM */}
                        <FormControlLabel
                            control={
                                <Checkbox
                                    checked={isPlant}
                                    onChange={(e) => {
                                        setIsPlant(e.target.checked);
                                        if (!e.target.checked) {
                                            // Reset form when unchecked
                                            setReviewerName("");
                                            setReviewStatus("pending");
                                            setSelectedSystems([]);
                                            setActionNote("");
                                        }
                                    }}
                                />
                            }
                            label={
                                <Typography sx={{ fontWeight: 600 }}>
                                    เกี่ยวข้องกับระบบในโรงงาน
                                </Typography>
                            }
                        />

                        {!isPlant && (
                            <Alert severity="info" sx={{ mb: 1 }}>
                                กรุณาเลือก "เกี่ยวข้องกับระบบในโรงงาน" เพื่อกรอกข้อมูลการตรวจสอบ หรือกดปุ่ม "ไม่เกี่ยวข้อง" ด้านล่าง
                            </Alert>
                        )}

                        {/* Reviewer Name */}
                        <TextField
                            label="ผู้ตรวจสอบ"
                            placeholder="ชื่อผู้ตรวจสอบ"
                            value={reviewerName}
                            onChange={(e) => setReviewerName(e.target.value)}
                            size="small"
                            fullWidth
                            disabled={formDisabled}
                        />

                        {/* Status */}
                        <FormControl size="small" fullWidth disabled={formDisabled}>
                            <InputLabel>สถานะ</InputLabel>
                            <Select
                                value={reviewStatus}
                                label="สถานะ"
                                onChange={(e) => setReviewStatus(e.target.value)}
                            >
                                <MenuItem value="pending">รอดำเนินการ</MenuItem>
                                <MenuItem value="in_progress">กำลังดำเนินการ</MenuItem>
                                <MenuItem value="done">ดำเนินการแล้ว</MenuItem>
                            </Select>
                        </FormControl>

                        {/* Systems */}
                        {allSystems.length > 0 && (
                            <Box>
                                <Typography variant="body2" sx={{ mb: 0.5, fontWeight: 600, color: formDisabled ? "text.disabled" : "text.primary" }}>
                                    ระบบที่เกี่ยวข้อง
                                </Typography>
                                <Box sx={{
                                    maxHeight: 200, overflow: "auto",
                                    border: "1px solid", borderColor: formDisabled ? "#e0e0e0" : "#bbb",
                                    borderRadius: 1, p: 1,
                                    opacity: formDisabled ? 0.5 : 1,
                                }}>
                                    {allSystems.map((sys) => (
                                        <FormControlLabel
                                            key={sys.id}
                                            control={
                                                <Checkbox
                                                    checked={selectedSystems.includes(sys.id)}
                                                    onChange={() => toggleSystem(sys.id)}
                                                    size="small"
                                                    disabled={formDisabled}
                                                />
                                            }
                                            label={sys.name}
                                            sx={{ display: "block" }}
                                        />
                                    ))}
                                </Box>
                            </Box>
                        )}

                        {/* Action Note */}
                        <TextField
                            label="หมายเหตุ / การดำเนินการ"
                            placeholder="รายละเอียดการดำเนินการ"
                            value={actionNote}
                            onChange={(e) => setActionNote(e.target.value)}
                            multiline
                            rows={3}
                            size="small"
                            fullWidth
                            disabled={formDisabled}
                        />

                        {/* Buttons */}
                        <Stack direction="row" spacing={2}>
                            {/* Save (only when plant related) */}
                            <Button
                                variant="contained"
                                startIcon={<SaveIcon />}
                                onClick={handleSaveReview}
                                disabled={saving || formDisabled || !reviewerName}
                            >
                                {saving ? "กำลังบันทึก..." : "บันทึกการตรวจสอบ"}
                            </Button>

                            {/* Mark as irrelevant (always available) */}
                            <Button
                                variant="outlined"
                                color="warning"
                                onClick={handleMarkIrrelevant}
                                disabled={saving}
                            >
                                ไม่เกี่ยวข้อง
                            </Button>
                        </Stack>
                    </Stack>
                </CardContent>
            </Card>

            {/* Snackbar */}
            <Snackbar
                open={snackbar.open}
                autoHideDuration={3000}
                onClose={() => setSnackbar((s) => ({ ...s, open: false }))}
            >
                <Alert severity={snackbar.severity} onClose={() => setSnackbar((s) => ({ ...s, open: false }))}>
                    {snackbar.message}
                </Alert>
            </Snackbar>
        </Box>
    );
}
