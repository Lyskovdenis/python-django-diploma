var mix = {
    methods: {
        setTag(id) {
            this.topTags = this.topTags.map(tag => ({
                ...tag,
                selected: tag.id === id ? !tag.selected : tag.selected
            }))
            this.getCatalogs(1)
        },
        setSort(id) {
            if (this.selectedSort?.id === id) {
                this.selectedSort = {
                    ...this.selectedSort,
                    selected: this.selectedSort.selected === 'dec' ? 'inc' : 'dec'
                }
            } else {
                const rule = this.sortRules.find(sort => sort.id === id)
                if (!rule) return
                this.selectedSort = { ...rule, selected: 'dec' }
            }
            this.getCatalogs(1)
        },
        getTags() {
            return this.getData('/api/tags/', { category: this.category })
                .then(data => {
                    this.topTags = data.map(tag => ({
                        ...tag,
                        selected: false
                    }))
                })
                .catch(() => {
                    this.topTags = []
                })
        },
        async initPriceSlider(bounds) {
            const min = Number(bounds.min)
            const max = Number(bounds.max)
            if (!Number.isFinite(min) || !Number.isFinite(max) || min > max) {
                throw new Error('Invalid price range')
            }
            this.filters.price.minValue = min
            this.filters.price.maxValue = max
            this.filter.minPrice = min
            this.filter.maxPrice = max
            await this.$nextTick()
            const $ = window.jQuery
            if (!$ || !$.fn.ionRangeSlider) {
                throw new Error('Price slider plugin is unavailable')
            }
            const sync = data => {
                this.filter.minPrice = Number(data.from).toFixed(2)
                this.filter.maxPrice = Number(data.to).toFixed(2)
                $('.rangePrice').text(
                    `${this.filter.minPrice} - ${this.filter.maxPrice}`
                )
            }
            const $input = $('[data-catalog-price]')
            const existing = $input.data('ionRangeSlider')
            if (existing) existing.destroy()
            $input.ionRangeSlider({
                type: 'double',
                min,
                max,
                from: min,
                to: max,
                step: 0.01,
                disable: min === max,
                onStart: sync,
                onChange: sync,
                onUpdate: sync
            })
        },
        getCatalogs(page = 1) {
            if (!this.priceReady) return Promise.resolve()
            const requestId = ++this.catalogRequestId
            this.catalogError = ''
            return this.getData('/api/catalog/', {
                filter: { ...this.filter },
                currentPage: page,
                category: this.category,
                sort: this.selectedSort?.id || 'date',
                sortType: this.selectedSort?.selected || 'dec',
                tags: this.topTags
                    .filter(tag => tag.selected)
                    .map(tag => tag.id),
                limit: 20
            })
                .then(data => {
                    if (requestId !== this.catalogRequestId) return
                    this.catalogCards = data.items
                    this.currentPage = data.currentPage
                    this.lastPage = data.lastPage
                })
                .catch(error => {
                    if (requestId !== this.catalogRequestId) return
                    this.catalogError = 'Не удалось загрузить каталог.'
                    console.error(error)
                })
        }
    },
    async mounted() {
        const match = location.pathname.match(/^\/catalog\/(\d+)\/?$/)
        this.category = match ? Number(match[1]) : null
        const rule = this.sortRules.find(sort => sort.id === 'price')
        this.selectedSort = rule ? { ...rule, selected: 'inc' } : null
        this.filter.name = new URLSearchParams(location.search).get('filter') || ''
        try {
            const data = await this.getData('/api/catalog/', {
                category: this.category,
                limit: 1
            })
            this.manufacturers = data.manufacturers || []
            this.attributeOptions = data.attributes || [];
            await this.initPriceSlider(data.priceRange)
            this.priceReady = true
            await this.getCatalogs(1)
        } catch (error) {
            this.catalogError = 'Не удалось подготовить фильтр цен.'
            console.error(error)
        }
        this.getTags()
    },
    beforeUnmount() {
        const $ = window.jQuery
        if (!$) return
        const slider = $('[data-catalog-price]').data('ionRangeSlider')
        if (slider) slider.destroy()
    },
    data() {
        return {
            category: null,
            catalogCards: [],
            manufacturers: [],
            attributeOptions: [],
            currentPage: 1,
            lastPage: 1,
            selectedSort: null,
            catalogRequestId: 0,
            catalogError: '',
            priceReady: false,
            filter: {
                name: '',
                manufacturer: '',
                attribute: '',
                minPrice: null,
                maxPrice: null,
                freeDelivery: false,
                available: true
            }
        }
    }
}
