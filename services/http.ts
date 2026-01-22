// HTTP服务 - 基于axios的封装
import axios, { type AxiosInstance, type AxiosRequestConfig, type AxiosResponse } from 'axios'
import { API_CONFIG } from '@/config/api'

// 扩展请求配置
export interface ExtendedAxiosRequestConfig extends AxiosRequestConfig {
  retry?: number
  retryDelay?: number
}

// 重试配置
export interface RetryConfig {
  retries: number
  retryDelay: number
}

class HttpService {
  private instance: AxiosInstance
  private defaultRetryConfig: RetryConfig = {
    retries: 3,
    retryDelay: 1000
  }

  constructor() {
    this.instance = axios.create({
      baseURL: API_CONFIG.BASE_URL,
      timeout: API_CONFIG.TIMEOUT,
      headers: {
        'Content-Type': 'application/json'
      }
    })

    this.setupInterceptors()
  }

  private setupInterceptors() {
    // 请求拦截器
    this.instance.interceptors.request.use(
      (config) => {
        // 自动添加认证token
        const token = localStorage.getItem('access_token')
        if (token) {
          config.headers.Authorization = `Bearer ${token}`
        }
        return config
      },
      (error) => {
        return Promise.reject(error)
      }
    )

    // 响应拦截器
    this.instance.interceptors.response.use(
      (response) => {
        return response.data
      },
      async (error) => {
        const config = error.config as ExtendedAxiosRequestConfig

        // 处理401未授权错误
        if (error.response?.status === 401) {
          // 清除token并重定向到登录页
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
          window.location.href = '/auth/login'
          return Promise.reject(error)
        }

        // 重试逻辑
        if (this.shouldRetry(error, config)) {
          config.retry = (config.retry || 0) + 1
          const delay = config.retryDelay || this.defaultRetryConfig.retryDelay
          
          await new Promise(resolve => setTimeout(resolve, delay))
          return this.instance(config)
        }

        return Promise.reject(error)
      }
    )
  }

  private shouldRetry(error: any, config: ExtendedAxiosRequestConfig): boolean {
    const maxRetries = config.retry || this.defaultRetryConfig.retries
    const currentRetry = config.retry || 0
    
    // 只对网络错误或5xx服务器错误重试
    const shouldRetry = (
      !error.response || 
      error.response.status >= 500 ||
      error.code === 'NETWORK_ERROR'
    )
    
    return shouldRetry && currentRetry < maxRetries
  }

  // GET请求
  async get<T = any>(url: string, config?: ExtendedAxiosRequestConfig): Promise<T> {
    return this.instance.get(url, config)
  }

  // POST请求
  async post<T = any>(url: string, data?: any, config?: ExtendedAxiosRequestConfig): Promise<T> {
    console.log(`POST ${url}`, data)
    return this.instance.post(url, data, config)
  }

  // PUT请求
  async put<T = any>(url: string, data?: any, config?: ExtendedAxiosRequestConfig): Promise<T> {
    return this.instance.put(url, data, config)
  }

  // DELETE请求
  async delete<T = any>(url: string, config?: ExtendedAxiosRequestConfig): Promise<T> {
    return this.instance.delete(url, config)
  }

  // PATCH请求
  async patch<T = any>(url: string, data?: any, config?: ExtendedAxiosRequestConfig): Promise<T> {
    return this.instance.patch(url, data, config)
  }

  // 上传文件
  async upload<T = any>(url: string, file: File | FormData, config?: ExtendedAxiosRequestConfig): Promise<T> {
    const formData = file instanceof FormData ? file : new FormData()
    if (file instanceof File) {
      formData.append('file', file)
    }

    return this.instance.post(url, formData, {
      ...config,
      headers: {
        ...config?.headers,
        'Content-Type': 'multipart/form-data'
      }
    })
  }

  // 下载文件
  async download(url: string, filename?: string, config?: ExtendedAxiosRequestConfig): Promise<void> {
    const response = await this.instance.get(url, {
      ...config,
      responseType: 'blob'
    })

    const blob = new Blob([response])
    const downloadUrl = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = downloadUrl
    link.download = filename || 'download'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(downloadUrl)
  }

  // 取消请求
  createCancelToken() {
    return axios.CancelToken.source()
  }

  // 检查是否为取消的请求
  isCancel(error: any): boolean {
    return axios.isCancel(error)
  }

  // 获取原始axios实例
  getInstance(): AxiosInstance {
    return this.instance
  }
}

// 创建并导出HTTP服务实例
const httpService = new HttpService()
export default httpService
