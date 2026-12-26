import { onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { errorMessage, type Page } from '../api'

const dateFormat = new Intl.DateTimeFormat('zh-CN', {
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

export function formatDate(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '—' : dateFormat.format(date)
}

export function usePagedList<Row>(fetchPage: (limit: number, offset: number) => Promise<Page<Row>>) {
  const pageSize = 20
  const page = ref(1)
  const total = ref(0)
  const rows = shallowRef<Row[]>([])
  const loading = ref(true)
  const error = ref('')
  let requestNumber = 0

  function changePage(target = page.value): Promise<void> {
    const request = ++requestNumber
    page.value = target
    loading.value = true
    error.value = ''

    return fetchPage(pageSize, (target - 1) * pageSize)
      .then((response): Promise<void> | undefined => {
        if (request !== requestNumber) return
        const last = Math.max(1, Math.ceil(response.total / pageSize))
        if (target > last) return changePage(last)
        rows.value = response.items
        total.value = response.total
      })
      .catch((failure: unknown) => {
        if (request === requestNumber) error.value = errorMessage(failure)
      })
      .finally(() => {
        if (request === requestNumber) loading.value = false
      })
  }

  onMounted(() => void changePage())
  onBeforeUnmount(() => { requestNumber += 1 })

  return { pageSize, page, total, rows, loading, error, changePage }
}
