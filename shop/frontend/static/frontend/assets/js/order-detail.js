var mix = {
	methods: {
		getOrder(orderId) {
			if(typeof orderId !== 'number') return
			this.getData(`/api/order/${orderId}/`)
				.then(data => {
					this.orderId = data.id
					this.createdAt = data.createdAt
					this.fullName = data.fullName
					this.phone = data.phone
					this.email = data.email
					this.deliveryType = data.deliveryType || 'ordinary'
                    this.city = data.city
                    this.address = data.address
                    this.paymentType = data.paymentType || 'online'
					this.status = data.status
					this.totalCost = data.totalCost
					this.products = data.products
					console.log(this.products)
					if (typeof data.paymentError !== 'undefined') {
						this.paymentError = data.paymentError
					}
				})
		},
		confirmOrder() {
    if (this.orderId === null) return

    this.postData(`/api/order/${this.orderId}/`, {
        fullName: this.fullName,
        phone: this.phone,
        email: this.email,
        deliveryType: this.deliveryType,
        city: this.city,
        address: this.address,
        paymentType: this.paymentType,
    }).then(({ data }) => {
        alert('Заказ подтвержден')
        location.assign(`/payment/${data.orderId}/`)
    }).catch(() => {
        console.warn('Ошибка при подтверждении заказа')
    })
},
		auth() {
			const username = document.querySelector('#username').value
			const password = document.querySelector('#password').value
			this.postData('/api/sign-in/', JSON.stringify({ username, password }))
				.then(({ data, status }) => {
					location.assign(`/order-detail/${this.orderId}/`)
				})
				.catch(() => {
					alert('Ошибка авторизации')
				})
		}
	},
	mounted() {
		if (location.pathname.startsWith('/order-detail/')) {
    const orderId = location.pathname.replace('/order-detail/', '').replace('/', '')
			this.orderId = orderId.length ? Number(orderId) : null
			this.getOrder(this.orderId);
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