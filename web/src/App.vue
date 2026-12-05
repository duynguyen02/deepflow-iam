<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import {
  darkTheme,
  NButton,
  NCard,
  NConfigProvider,
  NForm,
  NFormItem,
  NInput,
  NLayout,
  NLayoutContent,
  NLayoutHeader,
  NLayoutSider,
  NMenu,
  NMessageProvider,
  NSpace,
  NTag,
  NText,
  type MenuOption,
} from "naive-ui";
import {
  fetchMe,
  getStoredToken,
  login,
  setStoredToken,
  type UserView,
} from "./api/client";
import CatalogPanel from "./components/CatalogPanel.vue";
import RolesPanel from "./components/RolesPanel.vue";
import UsersPanel from "./components/UsersPanel.vue";
import { darkThemeOverrides, lightThemeOverrides } from "./styles/theme";

type SectionKey = "users" | "roles" | "catalog";

const sections: Array<{ key: SectionKey; label: string; subtitle: string }> = [
  { key: "users", label: "Users & Grants", subtitle: "Accounts, role bindings, and resource scopes" },
  { key: "roles", label: "Roles & Permissions", subtitle: "RBAC role definitions and service actions" },
  { key: "catalog", label: "Resource Catalog", subtitle: "Synced resources from deepflow-turbine" },
];

const menuOptions: MenuOption[] = sections.map((s) => ({ label: s.label, key: s.key }));

const isDark = ref(false);
const activeKey = ref<SectionKey>("users");
const activeSection = computed(() => sections.find((s) => s.key === activeKey.value) ?? sections[0]);

const currentUser = ref<UserView | null>(null);
const loginLoading = ref(false);
const loginError = ref("");
const loginForm = reactive({ username: "admin", password: "" });

async function restoreSession(): Promise<void> {
  if (!getStoredToken()) return;
  try {
    const me = await fetchMe();
    currentUser.value = me.user;
  } catch {
    setStoredToken(null);
    currentUser.value = null;
  }
}

async function handleLogin(): Promise<void> {
  loginLoading.value = true;
  loginError.value = "";
  try {
    const res = await login(loginForm.username.trim(), loginForm.password);
    setStoredToken(res.access_token);
    currentUser.value = res.user;
  } catch (err) {
    loginError.value = err instanceof Error ? err.message : "Sign in failed";
  } finally {
    loginLoading.value = false;
  }
}

function handleLogout(): void {
  setStoredToken(null);
  currentUser.value = null;
}

onMounted(() => {
  void restoreSession();
});
</script>

<template>
  <NConfigProvider
    :theme="isDark ? darkTheme : null"
    :theme-overrides="isDark ? darkThemeOverrides : lightThemeOverrides"
  >
    <NMessageProvider>
      <div
        v-if="!currentUser"
        style="min-height: 100dvh; display: flex; align-items: center; justify-content: center; padding: 24px"
      >
        <NCard title="deepflow-iam" style="max-width: 380px; width: 100%">
          <NForm label-placement="top" @submit.prevent="handleLogin">
            <NFormItem label="Username">
              <NInput v-model:value="loginForm.username" placeholder="admin" />
            </NFormItem>
            <NFormItem label="Password">
              <NInput
                v-model:value="loginForm.password"
                type="password"
                show-password-on="click"
                @keyup.enter="handleLogin"
              />
            </NFormItem>
            <NText v-if="loginError" type="error" style="display: block; margin-bottom: 12px">
              {{ loginError }}
            </NText>
            <NButton type="primary" block :loading="loginLoading" @click="handleLogin">
              Sign In
            </NButton>
          </NForm>
        </NCard>
      </div>

      <NLayout v-else has-sider style="height: 100dvh">
        <NLayoutSider bordered :width="230">
          <div style="padding: 16px; font-weight: 700; font-size: 16px">deepflow-iam</div>
          <NMenu v-model:value="activeKey" :options="menuOptions" />
        </NLayoutSider>

        <NLayout :native-scrollbar="false">
          <NLayoutHeader
            bordered
            style="padding: 12px 24px; display: flex; align-items: center; justify-content: space-between"
          >
            <div>
              <div style="font-weight: 600; font-size: 16px">{{ activeSection.label }}</div>
              <NText depth="3" style="font-size: 12px">{{ activeSection.subtitle }}</NText>
            </div>
            <NSpace align="center" :size="10">
              <NTag size="small" type="info">{{ currentUser.username }}</NTag>
              <NButton size="small" quaternary @click="isDark = !isDark">
                {{ isDark ? "Light" : "Dark" }}
              </NButton>
              <NButton size="small" secondary @click="handleLogout">Sign Out</NButton>
            </NSpace>
          </NLayoutHeader>

          <NLayoutContent style="padding: 20px 24px">
            <UsersPanel v-if="activeKey === 'users'" />
            <RolesPanel v-else-if="activeKey === 'roles'" />
            <CatalogPanel v-else />
          </NLayoutContent>
        </NLayout>
      </NLayout>
    </NMessageProvider>
  </NConfigProvider>
</template>
