<template>
  <el-card style="max-width:450px;margin:40px auto;padding:24px">
    <h3 style="text-align:center;margin-bottom:12px">登录</h3>
    <el-form :model="form" @submit.prevent="handleLogin" label-width="80px">
      <el-form-item label="用户名">
        <el-input v-model="form.username" placeholder="请输入用户名" clearable style="width:80%" />
      </el-form-item>
      <el-form-item label="密码">
        <el-input v-model="form.password" placeholder="请输入密码" show-password style="width:80%" />
      </el-form-item>
      <el-form-item label="角色">
        <el-select v-model="form.role" placeholder="选择角色" style="width:80%">
          <el-option label="销售" value="sales" />
          <el-option label="生产" value="production" />
          <el-option label="仓库" value="warehouse" />
          <el-option label="财务" value="finance" />
          <el-option label="总经理" value="manager" />
          <el-option label="研发" value="rnd" />
          <el-option label="售后" value="aftersales" />
        </el-select>
      </el-form-item>
      <el-form-item style="text-align:center">
        <el-button type="primary" :loading="loading" style="width:70%" @click="handleLogin">登录</el-button>
      </el-form-item>
      <el-form-item style="text-align:center;margin-top:6px">
        <el-button type="default" style="width:70%" @click="$router.push({ name: 'Register' })">注册新用户</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script>
import { mapActions } from 'vuex'
export default {
  data() {
    return { form: { username:'', password:'', role:'sales' }, loading:false }
  },
  methods: {
    ...mapActions('auth', { doLogin: 'login' }),
    async handleLogin() {
      if (!this.form.username) return this.$message.error('请输入用户名')
      if (!this.form.password) return this.$message.error('请输入密码')
      this.loading = true
      try {
        await this.doLogin({ username: this.form.username, password: this.form.password, role: this.form.role })
        this.$router.push({ name: 'Orders' })
      } catch (err) {
        const msg = (err && err.message) ? err.message : (err.response && err.response.data && err.response.data.error) || '登录失败'
        this.$message.error(msg)
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.login-card { padding: 0 }
</style>