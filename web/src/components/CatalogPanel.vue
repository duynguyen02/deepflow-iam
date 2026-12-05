<script setup lang="ts">
import { h, onMounted, reactive, ref } from "vue";
import {
  NButton,
  NCard,
  NDataTable,
  NInput,
  NSpace,
  NTag,
  useMessage,
  type DataTableColumns,
} from "naive-ui";
import {
  fetchCatalogResources,
  syncTurbineCatalog,
  type ResourceCatalogView,
} from "../api/client";

const message = useMessage();
const loading = ref(false);
const syncing = ref(false);
const rows = ref<ResourceCatalogView[]>([]);
const serviceFilter = ref("");
const typeFilter = ref("");

const pagination = reactive({
  page: 1,
  pageSize: 20,
  itemCount: 0,
});

async function loadCatalog(): Promise<void> {
  loading.value = true;
  try {
    const res = await fetchCatalogResources(
      pagination.page,
      pagination.pageSize,
      serviceFilter.value.trim() || undefined,
      typeFilter.value.trim() || undefined,
    );
    rows.value = res.data;
    pagination.itemCount = res.total;
  } catch (err) {
    message.error(err instanceof Error ? err.message : "Could not load resource catalog.");
  } finally {
    loading.value = false;
  }
}

async function handleSyncTurbine(): Promise<void> {
  syncing.value = true;
  try {
    const res = await syncTurbineCatalog();
    message.success(`Synced ${res.synced_count} resource(s) from ${res.service}.`);
    await loadCatalog();
  } catch (err) {
    message.error(err instanceof Error ? err.message : "Failed to sync from Turbine.");
  } finally {
    syncing.value = false;
  }
}

const columns: DataTableColumns<ResourceCatalogView> = [
  {
    title: "Service",
    key: "service",
    width: 110,
    render: (r) => h(NTag, { size: "small", type: "info" }, () => r.service),
  },
  {
    title: "Type",
    key: "resource_type",
    width: 120,
    render: (r) => h(NTag, { size: "small" }, () => r.resource_type),
  },
  {
    title: "Resource ID",
    key: "resource_id",
    width: 180,
    render: (r) => h("span", { style: "font-family: monospace" }, r.resource_id),
  },
  { title: "Display Name", key: "display_name" },
  {
    title: "Synced At",
    key: "synced_at",
    width: 190,
    render: (r) => new Date(r.synced_at).toLocaleString(),
  },
];

onMounted(() => {
  void loadCatalog();
});
</script>

<template>
  <NCard size="small">
    <NSpace vertical :size="12">
      <NSpace justify="space-between" align="center" wrap>
        <NSpace :size="8" align="center">
          <NInput
            v-model:value="serviceFilter"
            clearable
            size="small"
            placeholder="Filter service (e.g. turbine)"
            style="width: 180px"
            @keyup.enter="() => { pagination.page = 1; loadCatalog(); }"
            @clear="() => { pagination.page = 1; loadCatalog(); }"
          />
          <NInput
            v-model:value="typeFilter"
            clearable
            size="small"
            placeholder="Filter type (e.g. lake)"
            style="width: 180px"
            @keyup.enter="() => { pagination.page = 1; loadCatalog(); }"
            @clear="() => { pagination.page = 1; loadCatalog(); }"
          />
          <NButton size="small" secondary @click="loadCatalog">Refresh</NButton>
        </NSpace>
        <NButton size="small" type="primary" :loading="syncing" @click="handleSyncTurbine">
          Sync from Turbine
        </NButton>
      </NSpace>

      <NDataTable
        remote
        :loading="loading"
        :columns="columns"
        :data="rows"
        :pagination="pagination"
        :row-key="(row: ResourceCatalogView) => row.id"
        @update:page="(p: number) => { pagination.page = p; loadCatalog(); }"
      />
    </NSpace>
  </NCard>
</template>
