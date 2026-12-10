class StockService:

    def __init__(self, mindRepository):
        self.mindRepository = mindRepository

    def get_stock_info(self, name, ticker, traded_at, last_traded,
                       trading_vol, issue_date, current_price,
                       last_closing, price):

        if ticker:
            return self.mindRepository.find_by_ticker(ticker)

        if name:
            return self.mindRepository.find_by_name(name)

        if trading_vol:
            return self.mindRepository.trading_vol(trading_vol)

        if current_price:
            return self.mindRepository.current_price(current_price)

        if price:
            return self.mindRepository.price_between(price, price)

        pass

    def saveStock(self, stock_info):
        # validate, then self.mindRepository.save(...)
        pass

    def fetchStockList(self):
        # return self.mindRepository.find_all()
        pass

    def fetchStock(self):
        # look a stock up by name through the repository
        pass

    def updateStock(self, stock_id, stock_info):
        # self.mindRepository.update(...)
        pass

    def AiRecommendation(self, user_age, risk_apetite, amount, duration):
        # The recommendation logic will come here.
        pass
