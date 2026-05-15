<template>
  <div class="orders-container">
    <el-row :gutter="16">
      <el-col :span="4">
        <el-menu default-active="" class="el-menu-vertical-demo" @select="selectModule">
          <el-menu-item index="all" v-if="!modules || modules.length===0">全部模块</el-menu-item>
          <el-menu-item v-for="m in modules" :key="m.id" :index="m.id">{{ m.name }}</el-menu-item>
        </el-menu>
      </el-col>

      <el-col :span="20">
        <div style="display:flex;align-items:flex-start;justify-content:space-between;margin-bottom:10px">
          <div style="display:flex;gap:12px;align-items:flex-start">
            <el-input v-model="q" placeholder="搜索订单或客户" clearable style="width:260px" />
            <el-select v-model="statusFilter" multiple placeholder="状态" clearable style="width:220px">
              <el-option v-for="(label,key) in statusOptions" :key="key" :label="label" :value="Number(key)" />
            </el-select>
            <el-button v-if="(user && user.role==='sales')" type="primary" @click="createDemo">工单录入</el-button>
          </div>
        </div>

        <!-- create / edit dialog -->
        <div v-if="createDialog" class="custom-modal-overlay" @click.self="createDialog=false">
          <div class="custom-modal">
            <div class="custom-modal-header">
              <h3 style="margin:0">{{ editMode ? '修改工单' : '工单录入' }}</h3>
            </div>
            <div class="custom-modal-body" style="padding-top:12px">
              <el-form :model="newOrder" label-width="80px" ref="orderForm">
                <el-form-item label="订单号" v-if="editMode">
                  <el-input v-model="newOrder.id" disabled />
                </el-form-item>
                <el-form-item label="客户" prop="customer" :rules="[{ required: true, message: '客户不能为空', trigger: 'blur' }]">
                  <el-input v-model="newOrder.customer" placeholder="客户名称" />
                </el-form-item>
                <el-form-item label="金额" prop="amount" :rules="[{ required: true, message: '金额不能为空', trigger: 'blur' }]">
                  <div class="amount-input-wrapper">
                    <el-input-number v-model.number="newOrder.amount" :min="0" :controls="true" style="width:100%" />
                  </div>
                </el-form-item>

                <el-form-item label="地址" prop="address" :rules="[{ required: true, message: '地址不能为空', trigger: 'blur' }]">
                  <el-input v-model="newOrder.address" placeholder="客户地址" />
                </el-form-item>
                <el-form-item label="电话" prop="phone" :rules="[{ required: true, message: '电话不能为空', trigger: 'blur' }]">
                  <el-input v-model="newOrder.phone" placeholder="联系电话" />
                </el-form-item>
                <el-form-item label="发货日期" prop="ship_date" :rules="[{ required: true, message: '发货日期不能为空', trigger: 'change' }]">
                  <el-date-picker v-model="newOrder.ship_date" type="date" placeholder="选择发货日期" style="width:100%" :teleported="true" :append-to-body="true" popper-class="date-picker-popper" />
                </el-form-item>
                <el-form-item label="合同附件">
                  <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                    <el-upload
                      :action="'/api/orders/upload/'"
                      method="post"
                      :with-credentials="true"
                      :headers="uploadHeaders"
                      :on-success="handleUploadSuccess"
                      :on-error="handleUploadError"
                      :before-upload="beforeUpload"
                      :show-file-list="false"
                      :limit="10"
                      :multiple="true"
                      name="file"
                    >
                      <el-button size="small" type="primary">上传合同</el-button>
                    </el-upload>
                    <div v-for="(a,ai) in newOrder.attachments" :key="ai" class="attachment-item">
                      <a :href="a" target="_blank">{{ getFileName(a) }}</a>
                      <el-button type="danger" size="mini" @click.prevent="removeAttachment(ai)" style="margin-left:4px">删除</el-button>
                    </div>
                  </div>
                </el-form-item>

                <!-- 项目 放到最后，并让添加按钮纵向堆叠 -->
                <el-form-item label="项目">
                  <div class="project-list">
                    <div v-for="(it, idx) in newOrder.items" :key="idx" class="project-row">
                      <el-input v-model="it.name" placeholder="名称" class="project-name" />
                      <el-input-number v-model.number="it.qty" :min="1" class="project-qty" />
                      <el-button type="text" @click.prevent="removeItem(idx)">删除</el-button>
                    </div>
                    <div class="project-add">
                      <el-button type="primary" plain @click.prevent="addItem">添加项目</el-button>
                    </div>
                  </div>
                </el-form-item>
              </el-form>
            </div>
            <div class="custom-modal-footer" style="text-align:right;padding-top:12px">
              <el-button @click="createDialog=false">取消</el-button>
              <el-button @click="submitDraft" style="margin:0 8px">暂存</el-button>
              <el-button type="primary" @click="submitCreateOrUpdate">提交</el-button>
            </div>
          </div>
        </div>

        <el-card>
          <div style="margin-bottom:10px">
            <span style="margin-left:12px;color:#666" v-if="currentModule">{{ currentModule.content }}</span>
          </div>

          <el-table :data="filtered" style="width:100%" @row-dblclick="openRow">
            <el-table-column prop="id" label="订单号" />
            <el-table-column prop="customer" label="客户" />
            <el-table-column prop="amount" label="金额" />
            <el-table-column prop="status" label="状态">
              <template #default="{ row }">{{ statusMap[row.status] }}</template>
            </el-table-column>
            <el-table-column label="操作">
              <template #default="{ row }">
                <!-- for saved (待提交) orders, sales can modify or submit -->
                <template v-if="user && user.role==='sales' && row.status===0">
                  <el-button size="small" @click="openEdit(row)">修改</el-button>
                  <el-button size="small" type="primary" style="margin-left:8px" @click="submitFromRow(row)">提交</el-button>
                </template>
                <!-- existing behavior for other statuses -->
                <el-button v-else-if="user && roleStatuses.includes(row.status)" size="small" @click="goDetail(row)">查看</el-button>
                <el-button v-if="user && user.role==='sales' && row.status===8" size="small" @click="openEdit(row)" style="margin-left:8px">修改</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script>
import axios from 'axios'
import { mapGetters, mapActions } from 'vuex'
export default {
  data(){ return { q:'', statusFilter: [], selectedModule:null, createDialog:false, editMode:false, editingId:null, newOrder:{ id:'', customer:'', amount:0, items:[], itemsStr:'', address:'', phone:'', ship_date:null, attachments:[] } } },
  computed: {
    ...mapGetters('orders', ['all']),
    uploadHeaders(){
      function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
          const cookies = document.cookie.split(';');
          for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
              cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
              break;
            }
          }
        }
        return cookieValue;
      }
      
      const csrfToken = getCookie('csrftoken');
      console.log('CSRF Token from cookie:', csrfToken);
      
      return {
        'X-CSRFToken': csrfToken || ''
      };
    },
    statusMap() { return this.$store.state.orders.statusMap },
    statusOptions(){
      const sm = this.statusMap || {}
      const role = this.user && this.user.role
      if (role === 'sales') return sm
      if (role === 'production' || role === 'warehouse'){
        // 隐藏"待提交"(0)和"已完成"(7)
        const out = {}
        for (const k in sm){ if (Number(k) !== 0 && Number(k) !== 7) out[k]=sm[k] }
        return out
      }
      // 其他角色隐藏"待提交"(0)
      const out = {}
      for (const k in sm){ if (Number(k) !== 0) out[k]=sm[k] }
      return out
    },
    modules(){ return this.$store.getters['auth/modules'] },
    user(){ return this.$store.getters['auth/user'] },
    // role-specific statuses that this user should handle
    roleStatuses(){
      const r = this.user && this.user.role
      if (!r) return []
      if (r === 'sales') return [0,8]
      if (r === 'production' || r === 'warehouse'){
        // all statuses except '已完成'(7) and '待提交'(0)
        return Object.keys(this.statusMap || {}).map(k=>Number(k)).filter(s=>s!==7 && s!==0)
      }
      const map = {
        'finance': [3],
        'manager': [4],
        'rnd': [5],
        'aftersales': [6]
      }
      return map[r] || []
    },
    currentModule(){
      if (!this.modules) return null
      return this.modules.find(m=>m.id===this.selectedModule) || (this.modules.length?this.modules[0]:null)
    },
    filtered(){
      const role = this.user && this.user.role
      return this.all.filter(o=>{
        // 仓库和生产角色不显示"待提交"(status=0)的工单
        if ((role === 'production' || role === 'warehouse') && o.status === 0) {
          return false
        }
        
        if (this.q) {
          const v = this.q.toLowerCase()
          if (!(o.id.toLowerCase().includes(v) || (o.customer && o.customer.toLowerCase().includes(v)))) return false
        }
        if (Array.isArray(this.statusFilter) && this.statusFilter.length>0) {
          return this.statusFilter.includes(o.status)
        }
        return true
      })
    }
  },
  methods: {
    formatDate(date){
      if (!date) return null
      if (typeof date === 'string') return date
      if (date instanceof Date) {
        const year = date.getFullYear()
        const month = String(date.getMonth() + 1).padStart(2, '0')
        const day = String(date.getDate()).padStart(2, '0')
        return `${year}-${month}-${day}`
      }
      return String(date)
    },
    async goDetail(row){
      // perform auto-transition for roles that simply advance on "查看"
      const user = this.$store.getters['auth/user']
      const role = user && user.role
      const autoByRole = {
        'rnd': { from:5, action:'rnd_done' },
        'aftersales': { from:6, action:'finish' }
      }
      const opt = autoByRole[role]
      if (opt && row.status === opt.from){
        try{
          await this.transition({ id: row.id, actionName: opt.action })
          this.$message.success('状态已自动推进')
        } catch(e){
          this.$message.error('自动推进失败')
        }
      }
      this.$router.push({ name: 'OrderDetail', params: { id: row.id } })
    },

    openRow(row){ this.goDetail(row) },
    ...mapActions('orders', ['fetchAll','transition','create']),
    async createDemo(){
      // open dialog for real creation
      console.log('createDemo clicked', this.user)
      this.editMode = false
      this.editingId = null
      this.newOrder = { id:'', customer:'', amount:0, items:[{name:'', qty:1}], address:'', phone:'', ship_date:null, attachments:[] }
      this.createDialog = true
      this.$nextTick(()=>console.log('createDialog after set:', this.createDialog))
    },

    addItem(){
      if (!this.newOrder.items) this.newOrder.items = []
      this.newOrder.items.push({ name:'', qty:1 })
    },
    removeItem(idx){
      if (!this.newOrder.items) return
      this.newOrder.items.splice(idx,1)
    },


    async submitCreate(){
      if (!this.validateForm()) return
      try{
        const items = (this.newOrder.items && this.newOrder.items.length) ? this.newOrder.items.map(i=>({ name: (i.name||'产品'), qty: Number(i.qty) || 1 })) : []
        if (items.length === 0) return this.$message.error('请至少添加一个项目')
        const payload = { customer: this.newOrder.customer, amount: this.newOrder.amount, items, status: 3, address: this.newOrder.address, phone: this.newOrder.phone, ship_date: this.formatDate(this.newOrder.ship_date), attachments: this.newOrder.attachments }
        console.log('Submit create payload:', payload)
        const created = await this.create(payload)
        this.createDialog = false
        this.newOrder = { id:'', customer:'', amount:0, items:[], address:'', phone:'', ship_date:null, attachments:[] }
        this.$message.success('工单已提交，进入待财务审核')
        await this.fetchAll()
      } catch(e){
        const msg = (e.response && e.response.data && e.response.data.error) ? e.response.data.error : (e.message || '提交失败')
        this.$message.error(msg)
      }
    },
    openEdit(row){
      // open edit dialog and populate
      console.log('openEdit clicked', row)
      this.editMode = true
      this.editingId = row.id
      this.newOrder = { id: row.id, customer: row.customer, amount: row.amount, items: row.items || [], itemsStr: (row.items || []).map(i=>`${i.name}:${i.qty}`).join(','), address: row.address||'', phone: row.phone||'', ship_date: row.ship_date||null, attachments: row.attachments||[] }
      this.createDialog = true
      this.$nextTick(()=>console.log('createDialog after set (edit):', this.createDialog, 'editMode:', this.editMode))
    },

    async submitCreateOrUpdate(){
      if (!this.validateForm()) return
      if (this.editMode){
        try{
          const items = (this.newOrder.items && this.newOrder.items.length) ? this.newOrder.items.map(i=>({ name: (i.name||'产品'), qty: Number(i.qty) || 1 })) : []
          if (items.length === 0) return this.$message.error('请至少添加一个项目')
          const updated = await this.$store.dispatch('orders/update', { id: this.editingId, customer: this.newOrder.customer, amount: this.newOrder.amount, items, status: 3, address: this.newOrder.address, phone: this.newOrder.phone, ship_date: this.formatDate(this.newOrder.ship_date), attachments: this.newOrder.attachments })
          console.log('Submit update payload:', { id: this.editingId, ship_date: this.formatDate(this.newOrder.ship_date) })
          this.$message.success('订单已修改并提交，进入待财务审核')
          this.createDialog = false
          this.editMode = false
          this.editingId = null
          await this.fetchAll()
        } catch(e){
          const msg = (e.response && e.response.data && e.response.data.error) ? e.response.data.error : (e.message || '修改失败')
          this.$message.error(msg)
        }
      } else {
        await this.submitCreate()
      }
    },

    async submitFromRow(row){
      try{
        const updated = await this.$store.dispatch('orders/update', { id: row.id, status: 3 })
        this.$message.success('订单已提交，进入待财务审核')
        await this.fetchAll()
      } catch(e){
        const msg = (e.response && e.response.data && e.response.data.error) ? e.response.data.error : (e.message || '提交失败')
        this.$message.error(msg)
      }
    },

    async submitDraft(){
      if (!this.validateForm()) return
      try{
        const items = (this.newOrder.items && this.newOrder.items.length) ? this.newOrder.items.map(i=>({ name: (i.name||'产品'), qty: Number(i.qty) || 1 })) : []
        if (items.length === 0) return this.$message.error('请至少添加一个项目')
        const formattedDate = this.formatDate(this.newOrder.ship_date)
        console.log('Submit draft payload:', { ship_date: formattedDate })
        if (this.editMode){
          const updated = await this.$store.dispatch('orders/update', { id: this.editingId, customer: this.newOrder.customer, amount: this.newOrder.amount, items, status: 0, address: this.newOrder.address, phone: this.newOrder.phone, ship_date: formattedDate, attachments: this.newOrder.attachments })
          this.$message.success('订单已暂存')
        } else {
          const payload = { customer: this.newOrder.customer, amount: this.newOrder.amount, items, status: 0, address: this.newOrder.address, phone: this.newOrder.phone, ship_date: formattedDate, attachments: this.newOrder.attachments }
          const created = await this.create(payload)
          this.$message.success('工单已暂存')
        }
        this.createDialog = false
        this.editMode = false
        this.editingId = null
        this.newOrder = { id:'', customer:'', amount:0, items:[], address:'', phone:'', ship_date:null, attachments:[] }
        await this.fetchAll()
      } catch(e){
        const msg = (e.response && e.response.data && e.response.data.error) ? e.response.data.error : (e.message || '暂存失败')
        this.$message.error(msg)
      }
    },

    validateForm(){
      if (!this.newOrder.customer || !this.newOrder.customer.trim()){
        this.$message.error('客户不能为空')
        return false
      }
      if (this.newOrder.amount === undefined || this.newOrder.amount === null || this.newOrder.amount <= 0){
        this.$message.error('金额不能为空')
        return false
      }
      if (!this.newOrder.address || !this.newOrder.address.trim()){
        this.$message.error('地址不能为空')
        return false
      }
      if (!this.newOrder.phone || !this.newOrder.phone.trim()){
        this.$message.error('电话不能为空')
        return false
      }
      if (!this.newOrder.ship_date){
        this.$message.error('发货日期不能为空')
        return false
      }
      if (!this.newOrder.items || this.newOrder.items.length < 1){
        this.$message.error('项目至少要有一项')
        return false
      }
      if (!this.newOrder.attachments || this.newOrder.attachments.length < 1){
        this.$message.error('合同附件不能为空')
        return false
      }
      return true
    },


    async selectModule(mid){
      this.selectedModule = mid
      await this.fetchAll()
    },
    async doDefaultAction(row){
      // call a default action via unified API - here we map per module to an action
      let action = 'submit'
      // choose a reasonable action per status
            if (row.status === 3) action = 'finance_ok'
      else if (row.status === 4) action = 'manager_approve'
      else if (row.status === 5) action = 'rnd_done'
      else if (row.status === 6) action = 'finish'
      else if (row.status === 8) { this.$message.info('订单已被驳回'); return }
      try{
        const updated = await this.transition({ id: row.id, actionName: action })
        this.$message.success('操作已提交')
      } catch(e){
        this.$message.error('操作失败')
      }
    },
    handleUploadSuccess(resp, file){
      console.log('Upload response:', resp, file)
      const data = typeof resp === 'string' ? JSON.parse(resp) : resp
      if (data && (data.ok || data.success) && data.url){
        if (!this.newOrder.attachments) this.newOrder.attachments = []
        this.newOrder.attachments.push(data.url)
        this.$message.success('上传成功')
      } else if (data && data.url) {
        if (!this.newOrder.attachments) this.newOrder.attachments = []
        this.newOrder.attachments.push(data.url)
        this.$message.success('上传成功')
      } else {
        this.$message.error('上传失败：' + (data.error || '未知错误'))
      }
    },
    handleUploadError(err, file){
      console.error('Upload error:', err, file)
      let errorMsg = '上传失败'
      if (err && err.message) {
        errorMsg += ': ' + err.message
      }
      this.$message.error(errorMsg)
    },
    beforeUpload(file){
      // basic client-side validation: limit 10MB
      const max = 10 * 1024 * 1024
      if (file.size > max){
        this.$message.error('文件太大，最大10MB')
        return false
      }
      return true
    },
    removeAttachment(idx){
      if (!this.newOrder.attachments) return
      this.newOrder.attachments.splice(idx,1)
    },
    getFileName(url){
      if (!url) return 'unknown'
      try {
        const parts = url.split('/')
        return decodeURIComponent(parts[parts.length - 1])
      } catch(e) {
        return url.split('/').pop() || 'unknown'
      }
    }
  },
  mounted(){
    this.fetchAll()
    // 获取CSRF token，确保cookie被设置
    axios.get('/api/csrf-token/').then(r => {
      console.log('CSRF token cookie set successfully')
    }).catch(err => {
      console.error('Failed to get CSRF token:', err)
    })
    
    if (!this.modules || this.modules.length===0){
      axios.get('/api/modules/').then(r=>{
        this.$store.commit('auth/setModules', r.data.modules)
        if (r.data.modules && r.data.modules.length) this.selectedModule = r.data.modules[0].id
        // if backend returned user info, set statusFilter to role-specific statuses
        const user = r.data && r.data.user ? r.data.user : this.$store.getters['auth/user']
        if (user) {
          this.$store.commit('auth/setUser', user)
          this.statusFilter = this.roleStatuses.slice()
        }
      }).catch(()=>{})
    } else if (this.modules && this.modules.length) {
      this.selectedModule = this.modules[0].id
      // set default status filter based on stored user
      this.statusFilter = this.roleStatuses.slice()
    }
  }
}
</script>

<style scoped>
.orders-container { max-width: 900px; margin: 0 auto; }
.el-card { padding: 12px; }
.el-input, .el-select { width: 100%; }
.custom-modal-overlay{position:fixed;left:0;top:0;right:0;bottom:0;background:rgba(0,0,0,0.4);display:flex;align-items:center;justify-content:center;z-index:1000}
.custom-modal{background:white;padding:18px;border-radius:6px;min-width:520px;box-shadow:0 8px 20px rgba(0,0,0,0.15);z-index:1100;position:relative}
.custom-modal-header{border-bottom:1px solid #eee;padding-bottom:8px;margin-bottom:8px}
.custom-modal-footer{border-top:1px solid #eee;margin-top:8px;padding-top:8px}

.attachment-item{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;background:#f0f9eb;border:1px solid #e1f3d8;border-radius:4px;font-size:13px;color:#67c23a}
.attachment-item a{color:#409eff;text-decoration:none;font-weight:500}
.attachment-item a:hover{text-decoration:underline;color:#66b1ff}

.amount-input-wrapper{width:180px}

.project-list{display:block}
.project-row{display:flex;gap:8px;align-items:center;margin-bottom:8px}
.project-name{flex:1}
.project-qty{width:120px}
.project-add{margin-top:8px}</style>

<style>
.date-picker-popper{z-index:6000!important}
</style> 