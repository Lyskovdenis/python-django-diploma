var mix = {
    methods: {
        getOrder(orderId) {
            if (typeof orderId !== 'number') {
                return
            }

            this.getData(`/api/order/${orderId}/`)
                .then((data) => {
                    this.orderId = data.id
                    this.createdAt = data.createdAt
                    this.fullName = data.fullName
                    this.phone = data.phone
                    this.email = data.email
                    this.deliveryType = data.deliveryType
                    this.city = data.city
                    this.address = data.address
                    this.paymentType = data.paymentType
                    this.status = data.status
                    this.totalCost = data.totalCost
                    this.products = data.products

                    if (typeof data.paymentError !== 'undefined') {
                        this.paymentError = data.paymentError
                    }
                })
                .catch(() => {
                    console.warn('Ошибка при получении заказа')
                })
        },
        confirmOrder() {
            if (this.orderId === null) {
                return
            }

            const errors = []

            if (!this.fullName || this.fullName.trim().length < 3) {
                errors.push('Укажите ФИО.')
            }

            if (!this.phone || !this.phone.trim()) {
                errors.push('Укажите телефон.')
            }

            const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

            if (!this.email || !emailPattern.test(this.email.trim())) {
                errors.push('Укажите корректный e-mail.')
            }

            if (!this.deliveryType) {
                errors.push('Выберите способ доставки.')
            }

            if (!this.city || !this.city.trim()) {
                errors.push('Укажите город.')
            }

            if (!this.address || !this.address.trim()) {
                errors.push('Укажите адрес доставки.')
            }

            if (!this.paymentType) {
                errors.push('Выберите способ оплаты.')
            }

            if (errors.length) {
                alert(errors.join('\n'))
                return
            }

            this.postData(`/api/order/${this.orderId}/`, {
                fullName: this.fullName,
                phone: this.phone,
                email: this.email,
                deliveryType: this.deliveryType,
                city: this.city,
                address: this.address,
                paymentType: this.paymentType,
            }).then(({ data }) => {
                alert('Заказ подтверждён')
                location.assign(`/payment/${data.orderId}/`)
                }).catch((error) => {
        const data = error?.response?.data

        if (data?.errors) {
            alert(Object.values(data.errors).join('\n'))
        } else if (data?.error) {
            alert(data.error)
        } else {
            alert('Ошибка при подтверждении заказа.')
        }

        console.warn('Ошибка при подтверждении заказа', error)
    })
        },
        auth() {
            const username = document.querySelector('#username').value
            const password = document.querySelector('#password').value

            this.postData('/api/sign-in/', {
                username: username,
                password: password,
            }).then(() => {
                location.assign(`/order-detail/${this.orderId}/`)
            }).catch(() => {
                alert('Ошибка авторизации')
            })
        },
    },
    mounted() {
        if (location.pathname.startsWith('/order-detail/')) {
            const orderId = location.pathname
                .replace('/order-detail/', '')
                .replace('/', '')

            this.orderId = orderId ? Number(orderId) : null
            this.getOrder(this.orderId)
        }
    },
    data() {
        return {
            orderId: null,
            createdAt: null,
            fullName: null,
            phone: null,
            email: null,
            deliveryType: null,
            city: null,
            address: null,
            paymentType: null,
            status: null,
            totalCost: null,
            products: [],
            paymentError: null,
        }
    },
}