import React, { useCallback, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  FlatList,
  Platform,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useFocusEffect, useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { useAppTheme } from "../src/theme";
import { BottomNavigation } from "../src/components/ui";
import { usersService } from "../src/services/api/users";
import { reportsService } from "../src/services/api/reports";
import type { Schemas } from "../src/services/api/contracts";

type ActivityItem = Schemas["ActivityRead"];

export default function HistoryScreen() {
  const router = useRouter();
  const { colors, isDark } = useAppTheme();
  const insets = useSafeAreaInsets();

  const [items, setItems] = useState<ActivityItem[]>([]);
  const [typeFilter, setTypeFilter] = useState<"all" | "report" | "comment">("all");
  const [dateFilter, setDateFilter] = useState<"all" | "today" | "7d" | "30d">("all");
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const loadActivity = useCallback(async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      const res = await usersService.getActivity(1, 50);
      setItems(res.data ?? []);
    } catch (error: any) {
      setErrorMsg(error?.message || "Não foi possível carregar seu histórico.");
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadActivity();
    }, [loadActivity]),
  );

  const performDelete = async (item: ActivityItem) => {
    const label = item.type === "report" ? "relato" : "comentário";
    setDeletingId(item.id);
    try {
      if (item.type === "report") {
        await reportsService.deleteReport(item.report_id);
      } else {
        await reportsService.deleteComment(item.report_id, item.id);
      }
      setItems((prev) => prev.filter((x) => x.id !== item.id));
    } catch (error: any) {
      const msg = error?.message || `Não foi possível excluir o ${label}.`;
      setErrorMsg(msg);
      if (Platform.OS !== "web") {
        Alert.alert("Erro", msg);
      }
    } finally {
      setDeletingId(null);
    }
  };

  const handleDelete = (item: ActivityItem) => {
    const label = item.type === "report" ? "relato" : "comentário";
    const question = `Tem certeza que deseja excluir este ${label}? Essa ação não pode ser desfeita.`;
    if (Platform.OS === "web" && typeof window !== "undefined") {
      if (window.confirm(question)) {
        void performDelete(item);
      }
      return;
    }
    Alert.alert(`Excluir ${label}`, question, [
      { text: "Cancelar", style: "cancel" },
      {
        text: "Excluir",
        style: "destructive",
        onPress: () => void performDelete(item),
      },
    ]);
  };

  const formatDate = (iso: string) => {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return iso;
    return date.toLocaleDateString("pt-BR", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const filteredItems = items.filter((item) => {
    if (typeFilter !== "all" && item.type !== typeFilter) return false;
    if (dateFilter !== "all") {
      const created = new Date(item.created_at).getTime();
      if (Number.isNaN(created)) return false;
      const now = Date.now();
      const diffDays = (now - created) / (1000 * 60 * 60 * 24);
      if (dateFilter === "today" && diffDays > 1) return false;
      if (dateFilter === "7d" && diffDays > 7) return false;
      if (dateFilter === "30d" && diffDays > 30) return false;
    }
    return true;
  });

  return (
    <View style={[styles.safeArea, { backgroundColor: colors.screenBackground }]}>
      <View style={[styles.header, { borderBottomColor: colors.border, paddingTop: insets.top + 8 }]}>
        <TouchableOpacity
          onPress={() => router.back()}
          hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
          style={styles.backButton}
          accessibilityLabel="Voltar"
        >
          <Ionicons name="arrow-back" size={24} color={colors.text} />
        </TouchableOpacity>
        <Text style={[styles.headerTitle, { color: colors.text }]}>Meu histórico</Text>
        <View style={{ width: 24 }} />
      </View>

      <View style={[styles.filtersContainer, { borderBottomColor: colors.border }]}>
        <View style={styles.filterRow}>
          {(
            [
              { key: "all", label: "Todos" },
              { key: "report", label: "Relatos" },
              { key: "comment", label: "Comentários" },
            ] as const
          ).map((opt) => {
            const active = typeFilter === opt.key;
            return (
              <TouchableOpacity
                key={opt.key}
                onPress={() => setTypeFilter(opt.key)}
                style={[
                  styles.filterChip,
                  {
                    backgroundColor: active
                      ? colors.primaryPurple
                      : isDark
                        ? colors.surface
                        : "#F1F5F9",
                    borderColor: active ? colors.primaryPurple : colors.border,
                  },
                ]}
              >
                <Text
                  style={[
                    styles.filterChipText,
                    { color: active ? "#FFFFFF" : colors.text },
                  ]}
                >
                  {opt.label}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>

        <View style={styles.filterRow}>
          {(
            [
              { key: "all", label: "Qualquer data" },
              { key: "today", label: "Hoje" },
              { key: "7d", label: "7 dias" },
              { key: "30d", label: "30 dias" },
            ] as const
          ).map((opt) => {
            const active = dateFilter === opt.key;
            return (
              <TouchableOpacity
                key={opt.key}
                onPress={() => setDateFilter(opt.key)}
                style={[
                  styles.filterChip,
                  {
                    backgroundColor: active
                      ? colors.primaryPurple
                      : isDark
                        ? colors.surface
                        : "#F1F5F9",
                    borderColor: active ? colors.primaryPurple : colors.border,
                  },
                ]}
              >
                <Text
                  style={[
                    styles.filterChipText,
                    { color: active ? "#FFFFFF" : colors.text },
                  ]}
                >
                  {opt.label}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>
      </View>

      {loading ? (
        <View style={styles.centerBox}>
          <ActivityIndicator size="large" color={colors.primaryPurple} />
        </View>
      ) : errorMsg ? (
        <View style={styles.centerBox}>
          <Text style={[styles.emptyText, { color: colors.textMuted }]}>{errorMsg}</Text>
        </View>
      ) : (
        <FlatList
          data={filteredItems}
          keyExtractor={(item) => `${item.type}-${item.id}`}
          contentContainerStyle={styles.listContent}
          ListEmptyComponent={
            <View style={styles.centerBox}>
              <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                Você ainda não possui relatos ou comentários publicados.
              </Text>
            </View>
          }
          renderItem={({ item }) => {
            const isReport = item.type === "report";
            return (
              <TouchableOpacity
                activeOpacity={0.85}
                onPress={() =>
                  router.push({
                    pathname: "/",
                    params: { focusReportId: item.report_id },
                  })
                }
                style={[
                  styles.card,
                  {
                    backgroundColor: isDark ? colors.surface : "#FFFFFF",
                    borderColor: colors.border,
                  },
                ]}
              >
                <View style={styles.cardHeader}>
                  <View
                    style={[
                      styles.badge,
                      {
                        backgroundColor: isReport
                          ? isDark
                            ? "#3B1E54"
                            : "#EDE7F6"
                          : isDark
                            ? "#1E293B"
                            : "#E2E8F0",
                      },
                    ]}
                  >
                    <Text
                      style={[
                        styles.badgeText,
                        { color: isReport ? colors.primaryPurple : colors.text },
                      ]}
                    >
                      {isReport ? "Relato" : "Comentário"}
                    </Text>
                  </View>

                  <Text style={[styles.dateText, { color: colors.textMuted }]}>
                    {formatDate(item.created_at)}
                  </Text>

                  <TouchableOpacity
                    onPress={() => handleDelete(item)}
                    disabled={deletingId === item.id}
                    hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
                    accessibilityLabel={`Excluir ${isReport ? "relato" : "comentário"}`}
                  >
                    {deletingId === item.id ? (
                      <ActivityIndicator size="small" color="#DC2626" />
                    ) : (
                      <Ionicons name="trash-outline" size={20} color="#DC2626" />
                    )}
                  </TouchableOpacity>
                </View>

                <Text style={[styles.previewText, { color: colors.text }]} numberOfLines={3}>
                  {item.text?.trim() || "Sem descrição."}
                </Text>
              </TouchableOpacity>
            );
          }}
        />
      )}

      <BottomNavigation
        onTabPress={(tab) => router.push(tab as any)}
        onPanicPress={() => router.push("/emergency")}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    width: "100%",
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderBottomWidth: 1,
  },
  backButton: {
    padding: 4,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: "bold",
  },
  centerBox: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    padding: 32,
  },
  emptyText: {
    fontSize: 15,
    textAlign: "center",
    lineHeight: 22,
  },
  listContent: {
    padding: 16,
    paddingBottom: 100,
    gap: 12,
  },
  card: {
    borderRadius: 14,
    borderWidth: 1,
    padding: 14,
    gap: 8,
  },
  cardHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  badge: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  badgeText: {
    fontSize: 12,
    fontWeight: "700",
  },
  dateText: {
    fontSize: 12,
    flex: 1,
  },
  previewText: {
    fontSize: 14,
    lineHeight: 20,
  },
  filtersContainer: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    gap: 8,
    borderBottomWidth: 1,
  },
  filterRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  filterChip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
    borderWidth: 1,
  },
  filterChipText: {
    fontSize: 12,
    fontWeight: "600",
  },
});
