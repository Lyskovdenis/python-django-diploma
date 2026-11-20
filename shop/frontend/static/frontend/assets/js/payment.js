var mix = {
    methods: {
        getOrderId() {
            if (!location.pathname.startsWith('/payment/')) {
                return null
            }

            const orderId = location.pathname
                .replace('/payment/', '')
                .replace('/', '')

            return orderId ? Number(orderId) : null
        },
        loadOrder() {
            const orderId = this.getOrderId()

            if (!orderId) {
                return
            }

            this.getData(`/api/order/${orderId}/`)
                .then((data) => {
                    this.paymentType = data.paymentType
                    console.log('Способ оплаты заказа:', data.paymentType)
                })
                .catch((error) => {
                    console.warn('Не удалось получить данные заказа', error)
                })
        },
        validateCard() {
    const errors = []

    const cardNumber = String(this.number1 || '').replace(/\D/g, '')

    if (cardNumber.length !== 16) {
        errors.push('Укажите номер карты из 16 цифр.')
    }

    const month = String(this.month || '').trim()
    const year = String(this.year || '').trim()

    if (!/^(0[1-9]|1[0-2])$/.test(month)) {
        errors.push('Укажите корректный месяц: от 01 до 12.')
    }

    if (!/^\d{2}$/.test(year)) {
        errors.push('Укажите год в формате двух цифр.')
    }

    if (/^(0[1-9]|1[0-2])$/.test(month) && /^\d{2}$/.test(year)) {
        const now = new Date()
        const currentYear = now.getFullYear() % 100
        const currentMonth = now.getMonth() + 1
        const cardYear = Number(year)
        const cardMonth = Number(month)

        if (
            cardYear < currentYear ||
            (cardYear === currentYear && cardMonth < currentMonth)
        ) {
            errors.push('Срок действия карты истёк.')
        }
    }

    const cvv = String(this.code || '').trim()

    if (!/^\d{3}$/.test(cvv)) {
        errors.push('Укажите CVV из трёх цифр.')
    }

    if (!this.name || !this.name.trim()) {
        errors.push('Укажите ФИО владельца карты.')
    }

    return errors
},
        submitPayment() {
            const orderId = this.getOrderId()

            if (!orderId) {
                return
            }

            if (this.paymentType === 'someone') {
                this.postData(`/api/payment/${orderId}/`, {})
                    .then(() => {
                        alert('Заказ подтверждён. Оплата будет выполнена при получении.')
                        location.assign('/')
                    })
                    .catch(() => {
                        console.warn('Ошибка при подтверждении заказа')
                    })

                return
            }

            const errors = this.validateCard()

            if (errors.length) {
                alert(errors.join('\n'))
                return
            }

            this.postData(`/api/payment/${orderId}/`, {
                name: this.name,
                number: this.number1,
                year: this.year,
                month: this.month,
                code: this.code,
            }).then(() => {
                alert('Успешная оплата')

                this.number1 = ''
                this.name = ''
                this.year = ''
                this.month = ''
                this.code = ''

                location.assign('/')
            }).catch(() => {
                console.warn('Ошибка при оплате')
            })
        },
    },
    mounted() {
        this.loadOrder()
    },
    data() {
        return {
            number1: '',
            month: '',
            year: '',
            name: '',
            code: '',
            paymentType: '',
        }
    },
}