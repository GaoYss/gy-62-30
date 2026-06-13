<template>
  <section>
    <PageHeader eyebrow="预约" title="家属预约探视" description="家属提交探视申请，工作人员可登记预约状态和备注。" />

    <article class="panel">
      <h3>新建预约</h3>
      <AppointmentForm :model="form" :residents="residents" @submit="saveAppointment" />
      <p v-if="message" class="message">{{ message }}</p>
    </article>

    <article class="panel">
      <h3>预约列表</h3>
      <EmptyState v-if="appointments.length === 0" />
      <div v-else class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>老人</th>
              <th>家属</th>
              <th>探视时间</th>
              <th>人数</th>
              <th>状态</th>
              <th>延期状态</th>
              <th>备注</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in appointments" :key="item.id">
              <td>{{ item.resident.name }} · {{ item.resident.room_number }}</td>
              <td>{{ item.family_name }} · {{ item.family_phone }}</td>
              <td>{{ formatTime(item.visit_time) }}</td>
              <td>{{ item.visitor_count }}</td>
              <td><span :class="['badge', item.status]">{{ statusText[item.status] }}</span></td>
              <td>
                <span v-if="item.extension_status === 'none'" class="badge">无</span>
                <span v-else-if="item.extension_status === 'pending'" class="badge pending">待审核</span>
                <span v-else-if="item.extension_status === 'approved'" class="badge approved">已通过</span>
                <span v-else-if="item.extension_status === 'rejected'" class="badge rejected">已拒绝</span>
                <template v-if="item.extension_status !== 'none'">
                  <div class="ext-detail">{{ item.extension_reason }}</div>
                  <div v-if="item.extension_new_time" class="ext-detail">新时间：{{ formatTime(item.extension_new_time) }}</div>
                  <div v-if="item.extension_approved_by" class="ext-detail">审核人：{{ item.extension_approved_by }}</div>
                  <div v-if="item.extension_notes" class="ext-detail">审核备注：{{ item.extension_notes }}</div>
                </template>
              </td>
              <td>{{ item.notes || '无' }}</td>
              <td class="actions-cell">
                <button
                  v-if="canApplyExtension(item)"
                  class="btn-sm primary"
                  @click="openApplyExtension(item)"
                >申请延期</button>
                <button
                  v-if="item.extension_status === 'pending'"
                  class="btn-sm accent"
                  @click="openReviewExtension(item)"
                >审核延期</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </article>

    <div v-if="showApplyModal" class="modal-overlay" @click.self="closeApplyModal">
      <div class="modal">
        <h3>申请探视延期</h3>
        <div class="modal-body">
          <p class="modal-info">当前预约：{{ extensionTarget.family_name }} → {{ extensionTarget.resident?.name }}，原探视时间 {{ formatTime(extensionTarget.visit_time) }}</p>
          <label>
            延期原因
            <textarea v-model="applyForm.extension_reason" rows="3" required placeholder="请填写延期原因"></textarea>
          </label>
          <label>
            新的探视时间
            <input v-model="applyForm.extension_new_time" type="datetime-local" required />
          </label>
        </div>
        <div class="modal-footer">
          <button class="btn-sm" @click="closeApplyModal">取消</button>
          <button class="btn-sm primary" @click="submitApplyExtension">提交申请</button>
        </div>
      </div>
    </div>

    <div v-if="showReviewModal" class="modal-overlay" @click.self="closeReviewModal">
      <div class="modal">
        <h3>审核探视延期</h3>
        <div class="modal-body">
          <p class="modal-info">预约：{{ reviewTarget.family_name }} → {{ reviewTarget.resident?.name }}</p>
          <p class="modal-info">延期原因：{{ reviewTarget.extension_reason }}</p>
          <p class="modal-info">申请新时间：{{ formatTime(reviewTarget.extension_new_time) }}</p>
          <label>
            审核人姓名
            <input v-model="reviewForm.approved_by" required placeholder="请填写审核人姓名" />
          </label>
          <label>
            审核备注
            <textarea v-model="reviewForm.notes" rows="2" placeholder="可选填写审核备注"></textarea>
          </label>
          <div class="review-actions">
            <button class="btn-sm approved-btn" @click="submitReviewExtension('approve')">通过</button>
            <button class="btn-sm rejected-btn" @click="submitReviewExtension('reject')">拒绝</button>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-sm" @click="closeReviewModal">取消</button>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import AppointmentForm from '../components/AppointmentForm.vue'
import EmptyState from '../components/EmptyState.vue'
import PageHeader from '../components/PageHeader.vue'
import { appointmentsApi } from '../services/appointments'
import { residentsApi } from '../services/residents'

const residents = ref([])
const appointments = ref([])
const message = ref('')
const statusText = { pending: '待审核', approved: '已通过', rejected: '已拒绝', completed: '已完成', cancelled: '已取消' }
const extensionStatusText = { none: '无', pending: '待审核', approved: '已通过', rejected: '已拒绝' }
const initialForm = {
  resident_id: '',
  family_name: '',
  family_phone: '',
  relationship: '',
  visit_time: '',
  visitor_count: 1,
  status: 'pending',
  notes: ''
}
const form = reactive({ ...initialForm })

const showApplyModal = ref(false)
const showReviewModal = ref(false)
const extensionTarget = ref({})
const reviewTarget = ref({})
const applyForm = reactive({ extension_reason: '', extension_new_time: '' })
const reviewForm = reactive({ approved_by: '', notes: '' })

onMounted(async () => {
  await Promise.all([loadResidents(), loadAppointments()])
})

async function loadResidents() {
  residents.value = (await residentsApi.list()).results
}

async function loadAppointments() {
  appointments.value = (await appointmentsApi.list()).results
}

async function saveAppointment() {
  await appointmentsApi.create(form)
  Object.assign(form, initialForm)
  message.value = '预约已提交'
  await loadAppointments()
}

function canApplyExtension(item) {
  return item.status !== 'completed' && item.status !== 'cancelled' && item.extension_status !== 'pending'
}

function openApplyExtension(item) {
  extensionTarget.value = item
  applyForm.extension_reason = ''
  applyForm.extension_new_time = ''
  showApplyModal.value = true
}

function closeApplyModal() {
  showApplyModal.value = false
}

async function submitApplyExtension() {
  if (!applyForm.extension_reason.trim()) {
    message.value = '请填写延期原因'
    return
  }
  if (!applyForm.extension_new_time) {
    message.value = '请选择新的探视时间'
    return
  }
  try {
    await appointmentsApi.applyExtension(extensionTarget.value.id, {
      extension_reason: applyForm.extension_reason,
      extension_new_time: applyForm.extension_new_time
    })
    message.value = '延期申请已提交'
    closeApplyModal()
    await loadAppointments()
  } catch (e) {
    message.value = e.message
  }
}

function openReviewExtension(item) {
  reviewTarget.value = item
  reviewForm.approved_by = ''
  reviewForm.notes = ''
  showReviewModal.value = true
}

function closeReviewModal() {
  showReviewModal.value = false
}

async function submitReviewExtension(action) {
  if (!reviewForm.approved_by.trim()) {
    message.value = '请填写审核人姓名'
    return
  }
  try {
    await appointmentsApi.reviewExtension(reviewTarget.value.id, {
      action,
      approved_by: reviewForm.approved_by,
      notes: reviewForm.notes
    })
    message.value = action === 'approve' ? '延期申请已通过' : '延期申请已拒绝'
    closeReviewModal()
    await loadAppointments()
  } catch (e) {
    message.value = e.message
  }
}

function formatTime(value) {
  return value ? new Date(value).toLocaleString('zh-CN') : ''
}
</script>
