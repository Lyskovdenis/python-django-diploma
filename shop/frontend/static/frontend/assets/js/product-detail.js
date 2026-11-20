var mix = {
    computed: {
        tags () {
            if (!this.product?.tags) return []
            return this.product.tags
        }
    },
    methods: {
        changeCount (value) {
            this.count = this.count + value
            if (this.count < 1) this.count = 1
        },
        getCookie(name) {
            let cookieValue = null

            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';')

                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim()

                    if (cookie.substring(0, name.length + 1) === (name + '=')) {
                        cookieValue = decodeURIComponent(
                            cookie.substring(name.length + 1)
                        )
                        break
                    }
                }
            }

            return cookieValue
        },
        getProduct() {
            const productId = location.pathname.startsWith('/product/')
                ? Number(
                    location.pathname
                        .replace('/product/', '')
                        .replace('/', '')
                )
                : null

            this.getData(`/api/product/${productId}`).then(data => {
                this.product = {
                    ...this.product,
                    ...data
                }

                if (data.images.length) {
                    this.activePhoto = 0
                }
            }).catch(() => {
                this.product = {}
                console.warn('Ошибка при получении товара')
            })
        },
        async submitReview() {
            try {
                const response = await fetch(
                    `/api/product/${this.product.id}/reviews/`,
                    {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': this.getCookie('csrftoken'),
                        },
                        body: JSON.stringify({
                            author: this.review.author,
                            email: this.review.email,
                            text: this.review.text,
                            rate: this.review.rate,
                        }),
                    }
                )

                if (response.status === 401) {
                    window.location.href =
                        `/sign-in/?next=/product/${this.product.id}/`
                    return
                }

                if (!response.ok) {
                    console.warn('Ошибка при публикации отзыва')
                    return
                }

                const data = await response.json()

                this.product.reviews = data
                alert('Отзыв опубликован')

                this.review.author = ''
                this.review.email = ''
                this.review.text = ''
                this.review.rate = 5
            } catch (error) {
                console.warn('Ошибка при публикации отзыва', error)
            }
        },
        setActivePhoto(index) {
            this.activePhoto = index
        }
    },
    mounted () {
        this.getProduct()
    },
    data() {
        return {
            product: {},
            activePhoto: 0,
            count: 1,
            review: {
                author: '',
                email: '',
                text: '',
                rate: 5
            }
        }
    },
}