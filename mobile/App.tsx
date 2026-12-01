import React, { useEffect, useRef, useState } from "react";
import {
  FlatList,
  Pressable,
  SafeAreaView,
  StyleSheet,
  Text,
  TextInput,
  Vibration,
  View,
} from "react-native";
import { StatusBar } from "expo-status-bar";

interface DeckButton {
  id: string;
  label: string;
  icon: string;
  color: string;
  action_type: string;
  payload: string;
}

function normalizeWsUrl(input: string): string {
  const trimmed = input.trim();
  if (!trimmed) return "";
  if (trimmed.startsWith("ws://") || trimmed.startsWith("wss://")) {
    return trimmed.endsWith("/ws") ? trimmed : `${trimmed.replace(/\/$/, "")}/ws`;
  }
  if (trimmed.includes(":")) {
    return `ws://${trimmed}/ws`;
  }
  return `ws://${trimmed}:8765/ws`;
}

export default function App() {
  const [addressInput, setAddressInput] = useState("192.168.0.100");
  const [wsUrl, setWsUrl] = useState<string | null>(null);
  const [status, setStatus] = useState<"disconnected" | "connecting" | "connected">("disconnected");
  const [buttons, setButtons] = useState<DeckButton[]>([]);
  const [feedback, setFeedback] = useState<string>("Enter your PC's local IP address to connect");
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!wsUrl) return;

    let closedByUser = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      setStatus("connecting");
      setFeedback(`Connecting to ${wsUrl}...`);
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setStatus("connected");
        setFeedback("Connected to PC");
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "buttons" && Array.isArray(msg.buttons)) {
            setButtons(msg.buttons);
          } else if (msg.type === "ack") {
            setFeedback(msg.ok ? msg.detail || "Command executed!" : `Error: ${msg.error}`);
          }
        } catch {
          // Ignore malformed messages
        }
      };

      ws.onerror = () => {
        setFeedback("Failed to connect to PC");
      };

      ws.onclose = () => {
        setStatus("disconnected");
        wsRef.current = null;
        if (!closedByUser) {
          setFeedback("Disconnected. Reconnecting in 3s...");
          reconnectTimer = setTimeout(connect, 3000);
        }
      };
    };

    connect();

    return () => {
      closedByUser = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, [wsUrl]);

  const handleConnect = () => {
    const normalized = normalizeWsUrl(addressInput);
    if (normalized) setWsUrl(normalized);
  };

  const handlePressButton = (btn: DeckButton) => {
    if (wsRef.current?.readyState !== WebSocket.OPEN) {
      setFeedback("Not connected to PC.");
      return;
    }
    Vibration.vibrate(25);
    wsRef.current.send(JSON.stringify({ type: "trigger", id: btn.id }));
  };

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar style="light" />

      <View style={styles.header}>
        <Text style={styles.title}>🎛️ PC Deck</Text>
        <View
          style={[
            styles.badge,
            status === "connected" ? styles.badgeConnected : styles.badgeDisconnected,
          ]}
        >
          <Text style={styles.badgeText}>
            {status === "connected"
              ? "Connected"
              : status === "connecting"
              ? "Connecting..."
              : "Offline"}
          </Text>
        </View>
      </View>

      <View style={styles.connectBar}>
        <TextInput
          style={styles.input}
          value={addressInput}
          onChangeText={setAddressInput}
          placeholder="PC IP (e.g. 192.168.1.15)"
          placeholderTextColor="#6b7280"
          autoCapitalize="none"
          autoCorrect={false}
        />
        <Pressable style={styles.connectBtn} onPress={handleConnect}>
          <Text style={styles.connectBtnText}>Connect</Text>
        </Pressable>
      </View>

      <Text style={styles.feedback}>{feedback}</Text>

      <FlatList
        data={buttons}
        keyExtractor={(item) => item.id}
        numColumns={2}
        contentContainerStyle={styles.grid}
        columnWrapperStyle={styles.row}
        renderItem={({ item }) => (
          <Pressable
            onPress={() => handlePressButton(item)}
            style={({ pressed }) => [
              styles.deckBtn,
              { backgroundColor: item.color || "#374151" },
              pressed && styles.deckBtnPressed,
            ]}
          >
            <Text style={styles.deckIcon}>{item.icon || "⚡"}</Text>
            <Text style={styles.deckLabel} numberOfLines={2}>
              {item.label}
            </Text>
          </Pressable>
        )}
        ListEmptyComponent={
          <Text style={styles.empty}>
            Connect to your PC server to load your custom buttons.
          </Text>
        }
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#0f1117",
    paddingHorizontal: 16,
    paddingTop: 12,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
  },
  title: {
    color: "#f3f4f6",
    fontSize: 22,
    fontWeight: "700",
  },
  badge: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  badgeConnected: {
    backgroundColor: "rgba(16, 185, 129, 0.2)",
  },
  badgeDisconnected: {
    backgroundColor: "rgba(239, 68, 68, 0.2)",
  },
  badgeText: {
    color: "#f3f4f6",
    fontSize: 12,
    fontWeight: "600",
  },
  connectBar: {
    flexDirection: "row",
    gap: 8,
    marginBottom: 8,
  },
  input: {
    flex: 1,
    backgroundColor: "#1a1d27",
    borderColor: "#2e3345",
    borderWidth: 1,
    borderRadius: 10,
    color: "#f3f4f6",
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  connectBtn: {
    backgroundColor: "#5865f2",
    borderRadius: 10,
    paddingHorizontal: 16,
    justifyContent: "center",
  },
  connectBtnText: {
    color: "#ffffff",
    fontWeight: "700",
    fontSize: 14,
  },
  feedback: {
    color: "#9ca3af",
    fontSize: 12,
    marginBottom: 14,
  },
  grid: {
    paddingBottom: 24,
  },
  row: {
    gap: 12,
    marginBottom: 12,
  },
  deckBtn: {
    flex: 1,
    minHeight: 120,
    borderRadius: 16,
    padding: 14,
    justifyContent: "center",
    alignItems: "center",
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.14)",
  },
  deckBtnPressed: {
    opacity: 0.75,
    transform: [{ scale: 0.97 }],
  },
  deckIcon: {
    fontSize: 32,
    marginBottom: 8,
  },
  deckLabel: {
    color: "#ffffff",
    fontSize: 15,
    fontWeight: "700",
    textAlign: "center",
  },
  empty: {
    color: "#6b7280",
    textAlign: "center",
    marginTop: 40,
    fontSize: 14,
  },
});
