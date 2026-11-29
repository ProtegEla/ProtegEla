import React, { useState } from "react";
import {
  View,
  TextInput,
  Text,
  StyleSheet,
  TextInputProps,
  ViewStyle,
  Platform,
  Pressable,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { theme, useAppTheme } from "../../theme";

export interface InputProps extends TextInputProps {
  label?: string;
  error?: string;
  containerStyle?: ViewStyle;
}

/**
 * Componente de Input Reutilizável com suporte a estados de erro e modo escuro.
 */
export const Input: React.FC<InputProps> = ({
  label,
  error,
  containerStyle,
  style,
  placeholderTextColor,
  secureTextEntry,
  ...rest
}) => {
  const { colors } = useAppTheme();
  const [hidden, setHidden] = useState(Boolean(secureTextEntry));
  const showEye = Boolean(secureTextEntry);

  return (
    <View style={[styles.container, containerStyle]}>
      {label && <Text style={[styles.label, { color: colors.text }]}>{label}</Text>}
      <View
        style={[
          styles.inputWrapper,
          {
            backgroundColor: colors.inputBackground,
            borderColor: error ? colors.danger : colors.border,
          },
        ]}
      >
        <TextInput
          style={[styles.input, showEye && { paddingRight: 36 }, { color: colors.text }, style]}
          placeholderTextColor={placeholderTextColor || colors.textMuted}
          secureTextEntry={showEye ? hidden : false}
          {...rest}
        />
        {showEye && (
          <Pressable
            onPress={() => setHidden((prev) => !prev)}
            style={styles.eyeBtn}
            accessibilityLabel={hidden ? "Mostrar senha" : "Ocultar senha"}
          >
            <Ionicons
              name={hidden ? "eye-outline" : "eye-off-outline"}
              size={20}
              color={colors.textMuted}
            />
          </Pressable>
        )}
      </View>
      {!!error && <Text style={[styles.errorText, { color: colors.danger }]}>{error}</Text>}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    width: "100%",
    marginBottom: theme.spacing.md,
  },
  label: {
    fontSize: theme.typography.sizes.sm,
    fontWeight: theme.typography.weights.medium,
    marginBottom: theme.spacing.xs,
  },
  inputWrapper: {
    borderRadius: 20,
    minHeight: 52,
    justifyContent: "center",
    paddingHorizontal: theme.spacing.md,
    borderWidth: 1,
  },
  input: {
    fontSize: theme.typography.sizes.md,
    fontFamily: theme.typography.fontFamily,
    backgroundColor: "transparent",
    ...Platform.select({
      web: {
        outlineStyle: "none",
        outlineColor: "transparent",
        boxShadow: "none",
      } as any,
    }),
  },
  eyeBtn: {
    position: "absolute",
    right: 12,
    top: 0,
    bottom: 0,
    justifyContent: "center",
    paddingHorizontal: 4,
  },
  errorText: {
    fontSize: theme.typography.sizes.xs,
    marginTop: 4,
    marginLeft: theme.spacing.sm,
  },
});
