import React, { useEffect, useState } from "react";
import {
  StyleSheet,
  Text,
  View,
  ScrollView,
  TouchableOpacity,
  Alert,
  Modal,
  Platform,
  StatusBar,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { useAppTheme } from "../src/theme";
import { Input, Button, BottomNavigation } from "../src/components/ui";
import { useAuth } from "../src/features/auth/AuthContext";
import { authService } from "../src/services/api/auth";
import { usersService } from "../src/services/api/users";

/**
 * Tela de Configurações do Usuário.
 * - Dados Pessoais (nome, e-mail)
 * - 3 Contatos de Emergência (SOS)
 * - Segurança (mudança de senha exige senha atual)
 * - BottomNavigation persistente (botão SOS sempre visível — regra de ouro)
 */
export default function SettingsScreen() {
  const router = useRouter();
  const { colors, isDark } = useAppTheme();
  const { user, logout, updateNickname } = useAuth();
  const insets = useSafeAreaInsets();

  // ── Dados Pessoais ──────────────────────────────────────────────────────────
  const [name, setName] = useState(user?.nickname || "");
  const email = user?.email || "";

  // ── 3 Contatos de Emergência ────────────────────────────────────────────────
  const [contacts, setContacts] = useState([
    { name: "", phone: "" },
    { name: "", phone: "" },
    { name: "", phone: "" },
  ]);
  const [savingContacts, setSavingContacts] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);

  useEffect(() => {
    let active = true;
    usersService
      .getEmergencyContacts()
      .then((items) => {
        if (!active || !items.length) return;
        const padded = [0, 1, 2].map((idx) => ({
          name: items[idx]?.name ?? "",
          phone: items[idx]?.phone ?? "",
        }));
        setContacts(padded);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const updateContact = (
    index: number,
    field: "name" | "phone",
    value: string
  ) => {
    setContacts((prev) =>
      prev.map((c, i) => (i === index ? { ...c, [field]: value } : c))
    );
  };

  // ── Segurança ───────────────────────────────────────────────────────────────
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");

  // ── Exclusão de Conta (RF15 / LGPD) ─────────────────────────────────────────
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deletingAccount, setDeletingAccount] = useState(false);
  const [deleteModalError, setDeleteModalError] = useState("");

  // ── Feedback ────────────────────────────────────────────────────────────────
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  // ── Emergência (SOS persistente) ────────────────────────────────────────────
  const [isEmergencyModalOpen, setIsEmergencyModalOpen] = useState(false);
  const primaryContact = contacts[0];

  // ── Handlers ────────────────────────────────────────────────────────────────
  const handleSaveProfile = async () => {
    setErrorMsg("");
    const trimmed = name.trim();
    if (trimmed.length < 3) {
      const msg = "O apelido deve ter pelo menos 3 caracteres.";
      setErrorMsg(msg);
      Alert.alert("Apelido inválido", msg);
      return;
    }
    try {
      await usersService.updateProfile(trimmed);
      updateNickname(trimmed);
    } catch (error: any) {
      const msg =
        error?.response?.data?.error?.message ||
        error?.response?.data?.detail?.[0]?.msg ||
        error?.message ||
        "Não foi possível salvar o apelido.";
      setErrorMsg(msg);
      Alert.alert("Erro ao salvar apelido", msg);
      return;
    }
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 3000);
  };

  const handleSaveContacts = async () => {
    setErrorMsg("");
    setSavedSuccess(false);

    const valid = contacts
      .map((c, idx) => ({
        name: c.name.trim() || `Contato ${idx + 1}`,
        phone: c.phone.replace(/\D/g, ""),
        is_primary: idx === 0,
      }))
      .filter((c) => c.phone.length > 0);

    const invalid = valid.find((c) => c.phone.length < 10 || c.phone.length > 15);
    if (invalid) {
      const msg = `O número de "${invalid.name}" deve conter DDD + número (10 a 15 dígitos).`;
      setErrorMsg(msg);
      Alert.alert("Telefone inválido", msg);
      return;
    }

    if (valid.length > 0) {
      valid.forEach((c, idx) => {
        c.is_primary = idx === 0;
      });
    }

    setSavingContacts(true);
    try {
      const saved = await usersService.updateEmergencyContacts(valid);
      const padded = [0, 1, 2].map((idx) => ({
        name: saved[idx]?.name ?? "",
        phone: saved[idx]?.phone ?? "",
      }));
      setContacts(padded);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
    } catch (error: any) {
      console.warn("Erro ao salvar contatos:", error?.response?.data || error);
      const msg =
        error?.message ||
        error?.response?.data?.error?.message ||
        error?.response?.data?.detail?.[0]?.msg ||
        "Não foi possível salvar os contatos de emergência.";
      setErrorMsg(msg);
      Alert.alert("Erro ao salvar contatos", msg);
    } finally {
      setSavingContacts(false);
    }
  };

  const handleChangePassword = async () => {
    setErrorMsg("");
    setSavedSuccess(false);

    if (!currentPassword) {
      const msg = "Para alterar sua senha, confirme primeiro a senha atual.";
      setErrorMsg(msg);
      Alert.alert("Senha atual obrigatória", msg);
      return;
    }
    if (newPassword.length < 8) {
      const msg = "A nova senha deve ter pelo menos 8 caracteres.";
      setErrorMsg(msg);
      Alert.alert("Senha inválida", msg);
      return;
    }
    if (newPassword !== confirmNewPassword) {
      const msg = "A nova senha e a confirmação não são iguais.";
      setErrorMsg(msg);
      Alert.alert("Senhas não coincidem", msg);
      return;
    }
    setChangingPassword(true);
    try {
      await authService.changePassword(currentPassword, newPassword);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
      Alert.alert("Senha atualizada", "Sua senha foi alterada com sucesso.");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmNewPassword("");
    } catch (error: any) {
      const msg =
        error?.message ||
        error?.response?.data?.error?.message ||
        error?.response?.data?.detail?.[0]?.msg ||
        "Não foi possível alterar a senha. Verifique sua senha atual e os requisitos.";
      setErrorMsg(msg);
      Alert.alert("Erro ao alterar senha", msg);
    } finally {
      setChangingPassword(false);
    }
  };

  const handleDeleteAccount = async () => {
    setDeleteModalError("");
    if (!deletePassword) {
      const msg = "Informe sua senha atual para excluir a conta.";
      setDeleteModalError(msg);
      Alert.alert("Senha obrigatória", msg);
      return;
    }
    setDeletingAccount(true);
    try {
      await usersService.deleteAccount(deletePassword);
      setIsDeleteModalOpen(false);
      setDeletePassword("");
      logout();
      router.replace("/login");
    } catch (error: any) {
      const msg =
        error?.message ||
        error?.response?.data?.error?.message ||
        "Não foi possível excluir a conta. Verifique sua senha atual.";
      setDeleteModalError(msg);
      Alert.alert("Erro ao excluir conta", msg);
    } finally {
      setDeletingAccount(false);
    }
  };

  // ── Render ──────────────────────────────────────────────────────────────────
  return (
    <View style={[styles.safeArea, { backgroundColor: colors.screenBackground }]}>
      {/* Header */}
      <View style={[styles.header, { borderBottomColor: colors.border, paddingTop: insets.top + 8 }]}>
        <TouchableOpacity
          onPress={() => router.back()}
          hitSlop={{ top: 12, bottom: 12, left: 12, right: 12 }}
          style={styles.backButton}
          accessibilityLabel="Voltar"
        >
          <Ionicons name="arrow-back" size={24} color={colors.text} />
        </TouchableOpacity>
        <Text style={[styles.headerTitle, { color: colors.text }]}>Configurações</Text>
        <View style={{ width: 24 }} />
      </View>

      {/* Conteúdo rolável */}
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
      >
        {savedSuccess && (
          <View style={styles.successBanner}>
            <Ionicons name="checkmark-circle" size={20} color="#10B981" />
            <Text style={styles.successBannerText}>Dados salvos com sucesso!</Text>
          </View>
        )}

        {!!errorMsg && (
          <View style={styles.errorBanner}>
            <Ionicons name="alert-circle" size={20} color="#DC2626" />
            <Text style={styles.errorBannerText}>{errorMsg}</Text>
          </View>
        )}

        {/* ── Seção 1: Dados Pessoais ─────────────────────────────────────── */}
        <SectionTitle label="Dados Pessoais" color={colors.profileTitlePurple} />

        <Input
          label="Nome ou Apelido"
          value={name}
          onChangeText={setName}
          placeholder="Seu nome ou apelido"
        />
        <Input
          label="E-mail"
          value={email}
          editable={false}
          keyboardType="email-address"
          placeholder="seu.email@exemplo.com"
          style={{ opacity: 0.5 }}
        />

        <Button
          title="Salvar dados pessoais"
          onPress={handleSaveProfile}
          style={{ marginTop: 8, marginBottom: 28 }}
        />

        {/* ── Seção 2: Contatos de Emergência ─────────────────────────────── */}
        <SectionTitle
          label="Contatos de Emergência (SOS)"
          color={colors.profileTitlePurple}
          description="Estes números serão acionados ao confirmar o botão de emergência. O Contato 1 é o principal."
          descriptionColor={colors.textMuted}
        />

        {/* Aviso de fallback para 190 (Polícia) */}
        <View
          style={[
            styles.infoCard,
            {
              backgroundColor: isDark ? "#241B38" : "#EDE7F6",
              borderColor: colors.border,
            },
          ]}
        >
          <Ionicons name="information-circle" size={20} color={colors.primaryPurple} style={{ marginTop: 2 }} />
          <View style={{ flex: 1 }}>
            <Text style={[styles.infoCardText, { color: colors.text }]}>
              Caso você não queira cadastrar nenhum contato, nós ligamos para a Polícia (190).
            </Text>
            <Text style={[styles.infoCardSubtext, { color: colors.textMuted }]}>
              (Durante a fase de testes e desenvolvimento, utilizamos um número de simulação segura para validação das rotas).
            </Text>
          </View>
        </View>

        {contacts.map((contact, idx) => (
          <View
            key={idx}
            style={[
              styles.contactCard,
              {
                backgroundColor: isDark ? "#1E1430" : "#F5F3FF",
                borderColor: colors.border,
              },
            ]}
          >
            <Text style={[styles.contactLabel, { color: colors.profileTitlePurple }]}>
              Contato {idx + 1}{idx === 0 ? " (Principal)" : ""}
            </Text>
            <Input
              label="Nome"
              value={contact.name}
              onChangeText={(v) => updateContact(idx, "name", v)}
              placeholder={idx === 0 ? "Ex: Gabriela" : "Nome do contato"}
            />
            <Input
              label="Telefone"
              value={contact.phone}
              onChangeText={(v) => updateContact(idx, "phone", v)}
              keyboardType="phone-pad"
              placeholder="(11) 99999-9999"
            />
          </View>
        ))}

        <Button
          title={savingContacts ? "Salvando contatos..." : "Salvar contatos de emergência"}
          onPress={handleSaveContacts}
          disabled={savingContacts}
          style={{ marginTop: 8, marginBottom: 28 }}
        />

        {/* ── Seção 3: Segurança ──────────────────────────────────────────── */}
        <SectionTitle
          label="Segurança"
          color={colors.profileTitlePurple}
          description="Para alterar sua senha, confirme a senha atual primeiro."
          descriptionColor={colors.textMuted}
        />

        <Input
          label="Senha Atual"
          value={currentPassword}
          onChangeText={setCurrentPassword}
          secureTextEntry
          placeholder="Digite sua senha atual"
        />
        <Input
          label="Nova Senha"
          value={newPassword}
          onChangeText={setNewPassword}
          secureTextEntry
          placeholder="Mínimo 8 caracteres"
        />
        <Input
          label="Confirmar Nova Senha"
          value={confirmNewPassword}
          onChangeText={setConfirmNewPassword}
          secureTextEntry
          placeholder="Repita a nova senha"
        />

        <Button
          title={changingPassword ? "Alterando senha..." : "Alterar senha"}
          onPress={handleChangePassword}
          disabled={changingPassword}
          style={{ marginTop: 8, marginBottom: 28 }}
        />

        {/* ── Seção 4: Zona de Perigo (Exclusão de Conta) ─────────────────── */}
        <SectionTitle
          label="Exclusão de Conta"
          color="#DC2626"
          description="Ao excluir sua conta, seus dados pessoais, contatos e relatos serão removidos permanentemente (LGPD)."
          descriptionColor={colors.textMuted}
        />

        <TouchableOpacity
          style={styles.deleteAccountBtn}
          onPress={() => {
            setDeletePassword("");
            setDeleteModalError("");
            setIsDeleteModalOpen(true);
          }}
        >
          <Ionicons name="trash-outline" size={18} color="#FFFFFF" />
          <Text style={styles.deleteAccountBtnText}>Excluir minha conta</Text>
        </TouchableOpacity>
      </ScrollView>

      <Modal
        visible={!!errorMsg}
        transparent
        animationType="fade"
        onRequestClose={() => setErrorMsg("")}
      >
        <View style={styles.modalBackdrop}>
          <View
            style={[
              styles.modalCard,
              {
                backgroundColor: isDark ? colors.surface : "#FFFFFF",
                borderColor: colors.border,
              },
            ]}
          >
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <Ionicons name="alert-circle" size={22} color="#DC2626" />
              <Text style={[styles.modalTitle, { color: "#DC2626" }]}>
                Não foi possível salvar
              </Text>
            </View>
            <Text style={[styles.modalDesc, { color: colors.text }]}>
              {errorMsg}
            </Text>
            <View style={styles.modalActions}>
              <TouchableOpacity
                style={[styles.modalDangerBtn, { backgroundColor: colors.primaryPurple }]}
                onPress={() => setErrorMsg("")}
              >
                <Text style={styles.modalDangerText}>Entendi</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>

      <Modal
        visible={isDeleteModalOpen}
        transparent
        animationType="fade"
        onRequestClose={() => setIsDeleteModalOpen(false)}
      >
        <View style={styles.modalBackdrop}>
          <View
            style={[
              styles.modalCard,
              {
                backgroundColor: isDark ? colors.surface : "#FFFFFF",
                borderColor: colors.border,
              },
            ]}
          >
            <Text style={[styles.modalTitle, { color: "#DC2626" }]}>
              Excluir conta permanentemente
            </Text>
            <Text style={[styles.modalDesc, { color: colors.textMuted }]}>
              Digite sua senha atual para confirmar a exclusão definitiva da sua conta.
            </Text>
            <Input
              label="Senha atual"
              value={deletePassword}
              onChangeText={(text) => {
                setDeletePassword(text);
                if (deleteModalError) setDeleteModalError("");
              }}
              secureTextEntry
              placeholder="Digite sua senha"
            />
            {!!deleteModalError && (
              <Text style={styles.modalErrorText}>{deleteModalError}</Text>
            )}
            <View style={styles.modalActions}>
              <TouchableOpacity
                style={[styles.modalSecondaryBtn, { borderColor: colors.border }]}
                onPress={() => setIsDeleteModalOpen(false)}
                disabled={deletingAccount}
              >
                <Text style={[styles.modalSecondaryText, { color: colors.textMuted }]}>
                  Cancelar
                </Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.modalDangerBtn, { opacity: deletingAccount ? 0.6 : 1 }]}
                onPress={handleDeleteAccount}
                disabled={deletingAccount}
              >
                <Text style={styles.modalDangerText}>
                  {deletingAccount ? "Excluindo..." : "Confirmar exclusão"}
                </Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>

      {/* ── BottomNavigation PERSISTENTE (regra de ouro: SOS sempre visível) ── */}
      <BottomNavigation
        onTabPress={(tab) => router.push(tab as any)}
        onPanicPress={() => router.push("/emergency")}
      />
    </View>
  );
}

// ── Componente auxiliar para título de seção ──────────────────────────────────
function SectionTitle({
  label,
  color,
  description,
  descriptionColor,
}: {
  label: string;
  color: string;
  description?: string;
  descriptionColor?: string;
}) {
  return (
    <View style={{ marginBottom: description ? 4 : 12 }}>
      <Text style={[styles.sectionTitle, { color }]}>{label}</Text>
      {description && (
        <Text style={[styles.sectionDescription, { color: descriptionColor }]}>
          {description}
        </Text>
      )}
    </View>
  );
}

// ── Estilos ───────────────────────────────────────────────────────────────────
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
  scrollContent: {
    padding: 20,
    maxWidth: 500,
    width: "100%",
    alignSelf: "center",
  },
  successBanner: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#ECFDF5",
    padding: 12,
    borderRadius: 12,
    marginBottom: 16,
    gap: 8,
    borderWidth: 1,
    borderColor: "#A7F3D0",
  },
  successBannerText: {
    color: "#065F46",
    fontSize: 14,
    fontWeight: "600",
  },
  errorBanner: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#FEF2F2",
    padding: 12,
    borderRadius: 12,
    marginBottom: 16,
    gap: 8,
    borderWidth: 1,
    borderColor: "#FECACA",
  },
  errorBannerText: {
    color: "#991B1B",
    fontSize: 14,
    fontWeight: "600",
    flex: 1,
  },
  modalErrorText: {
    color: "#DC2626",
    fontSize: 13,
    fontWeight: "600",
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: "bold",
    marginBottom: 4,
  },
  sectionDescription: {
    fontSize: 12,
    marginBottom: 12,
    lineHeight: 18,
  },
  contactCard: {
    borderRadius: 14,
    borderWidth: 1,
    padding: 14,
    marginBottom: 12,
  },
  contactLabel: {
    fontSize: 13,
    fontWeight: "700",
    marginBottom: 8,
    textTransform: "uppercase",
    letterSpacing: 0.5,
  },
  infoCard: {
    flexDirection: "row",
    gap: 10,
    padding: 12,
    borderRadius: 12,
    borderWidth: 1,
    marginBottom: 16,
    alignItems: "flex-start",
  },
  infoCardText: {
    fontSize: 13,
    fontWeight: "600",
    lineHeight: 18,
  },
  infoCardSubtext: {
    fontSize: 11,
    marginTop: 4,
    lineHeight: 15,
  },
  deleteAccountBtn: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    backgroundColor: "#DC2626",
    borderRadius: 12,
    paddingVertical: 14,
    marginTop: 8,
    marginBottom: 40,
  },
  deleteAccountBtnText: {
    color: "#FFFFFF",
    fontSize: 15,
    fontWeight: "700",
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.5)",
    justifyContent: "center",
    alignItems: "center",
    padding: 20,
  },
  modalCard: {
    width: "100%",
    maxWidth: 400,
    borderRadius: 16,
    borderWidth: 1,
    padding: 20,
    gap: 12,
  },
  modalTitle: {
    fontSize: 17,
    fontWeight: "700",
  },
  modalDesc: {
    fontSize: 13,
    lineHeight: 18,
  },
  modalActions: {
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 10,
    marginTop: 4,
  },
  modalSecondaryBtn: {
    paddingVertical: 10,
    paddingHorizontal: 14,
    borderRadius: 10,
    borderWidth: 1,
  },
  modalSecondaryText: {
    fontSize: 14,
    fontWeight: "600",
  },
  modalDangerBtn: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 10,
    backgroundColor: "#DC2626",
  },
  modalDangerText: {
    color: "#FFFFFF",
    fontSize: 14,
    fontWeight: "700",
  },
});
