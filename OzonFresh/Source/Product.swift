struct Product: Identifiable {
    let id: String
    let name: String
    let price: Int
    var oldPrice: Int?
    var weight: String?
    var tags: [Tag] = []
    var rating: String?
    var reviews: String?

    enum Tag: String, Hashable {
        case combo = "Есть комбо"
        case fresh = "Ozon fresh"
        case hot = "Горячее"
        case last = "Последний товар"
    }

    var priceText: String { "\(price) ₽" }

    static let meat = Product(id: "chebureki", name: "Чебуреки с мясом", price: 239,
                              tags: [.combo, .hot], rating: "4.8", reviews: "9 417")
    static let crepes = Product(id: "crepes", name: "Блинчики Хачапури", price: 239,
                                weight: "150 гр", tags: [.combo, .fresh], rating: "4.9", reviews: "2 208")
    static let schnitzel = Product(id: "schnitzel", name: "Шницель куриный с пюре", price: 309,
                                   weight: "250 гр", tags: [.fresh, .last], rating: "4.9",
                                   reviews: "12 454")
    static let chips = Product(id: "maretti", name: "Брускетты - ломтики Maretti со вкусом сыра",
                               price: 107, oldPrice: 119, weight: "70 гр", rating: "4.9", reviews: "38 711")
    static let bar = Product(id: "snickers", name: "Батончик Snickers Super", price: 79)
    static let candy = Product(id: "mms", name: "Подарок M&M’s «Варежка»", price: 209)

    static let suggestions: [Product] = [.meat, .crepes, .schnitzel, .chips, .bar, .candy]
    static let mood: [Product] = [.bar, .candy, .chips, .crepes, .meat, .schnitzel]
}
