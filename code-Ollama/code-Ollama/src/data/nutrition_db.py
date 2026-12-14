import os, csv, json
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field, asdict
from ..utils.exceptions import NutritionDataError, DatabaseError


@dataclass
class FoodItem:
    name: str
    category: str
    serving_size: int
    calories: int
    protein: float
    fat: float
    carbs: float
    fiber: float = 0.0
    sodium: int = 0
    allergens: List[str] = field(default_factory=list)
    risk_tags: List[str] = field(default_factory=list)
    price_range: str = ""
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return asdict(self)

    def health_score(self) -> int:
        score = 100
        if "高油" in self.risk_tags: score -= 15
        if "高盐" in self.risk_tags: score -= 15
        if "高糖" in self.risk_tags: score -= 20
        if self.fat > 20: score -= 10
        if self.sodium > 800: score -= 10
        if self.fiber >= 3: score += 10
        if self.protein >= 15: score += 5
        return max(0, min(100, score))


FOOD_DATABASE: List[Dict] = [
    {"name":"白米饭","category":"主食","serving_size":200,"calories":232,"protein":4.8,"fat":0.6,"carbs":51.2,"fiber":0.8,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"1.5-2.0","tags":["主食","基础"]},
    {"name":"杂粮饭","category":"主食","serving_size":200,"calories":210,"protein":5.2,"fat":1.0,"carbs":45.0,"fiber":3.5,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"2.0-2.5","tags":["主食","粗粮","推荐"]},
    {"name":"馒头","category":"主食","serving_size":150,"calories":357,"protein":10.5,"fat":10.2,"carbs":53.0,"fiber":2.0,"sodium":25,"allergens":["小麦"],"risk_tags":[],"price_range":"1.0-1.5","tags":["主食"]},
    {"name":"花卷","category":"主食","serving_size":120,"calories":280,"protein":8.0,"fat":8.5,"carbs":43.0,"fiber":1.5,"sodium":20,"allergens":["小麦"],"risk_tags":[],"price_range":"1.0-1.5","tags":["主食"]},
    {"name":"全麦面包","category":"主食","serving_size":100,"calories":246,"protein":9.0,"fat":3.2,"carbs":45.0,"fiber":6.0,"sodium":130,"allergens":["小麦"],"risk_tags":[],"price_range":"2.0-3.0","tags":["主食","粗粮","推荐"]},
    {"name":"素面（清汤）","category":"主食","serving_size":350,"calories":380,"protein":12.0,"fat":5.0,"carbs":72.0,"fiber":2.0,"sodium":400,"allergens":["小麦"],"risk_tags":[],"price_range":"3.0-4.0","tags":["主食"]},
    {"name":"牛肉面","category":"主食","serving_size":400,"calories":520,"protein":28.0,"fat":15.0,"carbs":65.0,"fiber":2.0,"sodium":600,"allergens":["小麦"],"risk_tags":["高盐"],"price_range":"5.0-7.0","tags":["主食","荤"]},
    {"name":"炸酱面","category":"主食","serving_size":400,"calories":580,"protein":22.0,"fat":18.0,"carbs":78.0,"fiber":3.0,"sodium":700,"allergens":["小麦","大豆"],"risk_tags":["高盐"],"price_range":"4.0-6.0","tags":["主食"]},
    {"name":"炒米粉","category":"主食","serving_size":350,"calories":490,"protein":15.0,"fat":14.0,"carbs":72.0,"fiber":2.5,"sodium":550,"allergens":["小麦"],"risk_tags":["高油","高盐"],"price_range":"4.0-5.0","tags":["主食"]},
    {"name":"饺子（猪肉）","category":"主食","serving_size":300,"calories":640,"protein":28.0,"fat":22.0,"carbs":80.0,"fiber":2.0,"sodium":450,"allergens":["小麦"],"risk_tags":["高油"],"price_range":"8.0-12.0","tags":["主食"]},
    {"name":"饺子（素馅）","category":"主食","serving_size":300,"calories":420,"protein":16.0,"fat":8.0,"carbs":75.0,"fiber":4.0,"sodium":300,"allergens":["小麦"],"risk_tags":[],"price_range":"6.0-10.0","tags":["主食","素菜"]},
    {"name":"包子（鲜肉）","category":"主食","serving_size":200,"calories":480,"protein":20.0,"fat":18.0,"carbs":55.0,"fiber":1.5,"sodium":400,"allergens":["小麦"],"risk_tags":["高油"],"price_range":"4.0-5.0","tags":["主食"]},
    {"name":"包子（豆沙）","category":"主食","serving_size":180,"calories":420,"protein":10.0,"fat":8.0,"carbs":82.0,"fiber":4.0,"sodium":50,"allergens":["小麦"],"risk_tags":["高糖"],"price_range":"3.0-4.0","tags":["主食","甜点"]},
    {"name":"煎饼果子","category":"主食","serving_size":250,"calories":550,"protein":22.0,"fat":18.0,"carbs":72.0,"fiber":3.0,"sodium":500,"allergens":["小麦","鸡蛋"],"risk_tags":["高油","高盐"],"price_range":"4.0-6.0","tags":["主食","小吃"]},
    {"name":"三明治","category":"主食","serving_size":200,"calories":420,"protein":18.0,"fat":15.0,"carbs":48.0,"fiber":3.0,"sodium":380,"allergens":["小麦","鸡蛋","乳制品"],"risk_tags":[],"price_range":"5.0-8.0","tags":["主食"]},
    {"name":"小米粥配鸡蛋","category":"主食","serving_size":280,"calories":220,"protein":12.0,"fat":7.0,"carbs":30.0,"fiber":3.0,"sodium":10,"allergens":["鸡蛋"],"risk_tags":[],"price_range":"3.0-4.0","tags":["主食","早餐","推荐"]},
    {"name":"蒸饺（三鲜）","category":"主食","serving_size":200,"calories":380,"protein":18.0,"fat":10.0,"carbs":52.0,"fiber":2.5,"sodium":320,"allergens":["小麦","鸡蛋"],"risk_tags":["高盐"],"price_range":"6.0-9.0","tags":["主食","小吃"]},
    {"name":"馄饨","category":"主食","serving_size":300,"calories":420,"protein":16.0,"fat":14.0,"carbs":52.0,"fiber":1.5,"sodium":480,"allergens":["小麦"],"risk_tags":["高油","高盐"],"price_range":"5.0-7.0","tags":["主食","小吃"]},
    {"name":"汉堡（鸡腿）","category":"主食","serving_size":250,"calories":620,"protein":32.0,"fat":30.0,"carbs":62.0,"fiber":2.0,"sodium":680,"allergens":["小麦","鸡蛋","乳制品"],"risk_tags":["高油","高盐"],"price_range":"12.0-18.0","tags":["主食","快餐"]},
    {"name":"鸡肉卷","category":"主食","serving_size":220,"calories":480,"protein":26.0,"fat":18.0,"carbs":52.0,"fiber":2.5,"sodium":450,"allergens":["小麦"],"risk_tags":["高油"],"price_range":"8.0-12.0","tags":["主食","快餐"]},
    {"name":"皮蛋瘦肉粥","category":"主食","serving_size":350,"calories":280,"protein":14.0,"fat":8.0,"carbs":38.0,"fiber":2.0,"sodium":450,"allergens":["鸡蛋"],"risk_tags":["高盐"],"price_range":"4.0-6.0","tags":["主食","早餐"]},
    {"name":"牛奶燕麦粥","category":"主食","serving_size":300,"calories":250,"protein":12.0,"fat":8.0,"carbs":38.0,"fiber":4.5,"sodium":60,"allergens":["乳制品"],"risk_tags":[],"price_range":"3.5-5.0","tags":["主食","粗粮","推荐"]},
    {"name":"蒸玉米","category":"主食","serving_size":150,"calories":168,"protein":4.5,"fat":2.5,"carbs":36.0,"fiber":4.5,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"2.0-3.0","tags":["主食","粗粮","推荐"]},
    {"name":"蒸紫薯","category":"主食","serving_size":150,"calories":114,"protein":2.4,"fat":0.3,"carbs":27.0,"fiber":4.0,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"2.0-3.0","tags":["主食","粗粮","推荐"]},
    {"name":"蒸南瓜","category":"主食","serving_size":200,"calories":94,"protein":2.0,"fat":0.5,"carbs":22.0,"fiber":2.5,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"1.5-2.5","tags":["主食","粗粮","推荐"]},
    {"name":"烤红薯","category":"主食","serving_size":200,"calories":172,"protein":2.0,"fat":0.2,"carbs":39.0,"fiber":3.0,"sodium":60,"allergens":[],"risk_tags":["高糖"],"price_range":"2.5-3.5","tags":["主食","小吃","粗粮"]},
    {"name":"韭菜鸡蛋饼","category":"主食","serving_size":200,"calories":320,"protein":16.0,"fat":14.0,"carbs":38.0,"fiber":2.5,"sodium":300,"allergens":["小麦","鸡蛋"],"risk_tags":["高油"],"price_range":"4.0-6.0","tags":["主食","早餐"]},
    {"name":"葱油饼","category":"主食","serving_size":200,"calories":400,"protein":8.0,"fat":18.0,"carbs":52.0,"fiber":2.0,"sodium":450,"allergens":["小麦"],"risk_tags":["高油","高盐"],"price_range":"3.0-5.0","tags":["主食","小吃"]},
    {"name":"红烧肉","category":"荤菜","serving_size":150,"calories":540,"protein":25.0,"fat":45.0,"carbs":8.0,"fiber":0.5,"sodium":350,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"6.0-8.0","tags":["荤菜"]},
    {"name":"糖醋里脊","category":"荤菜","serving_size":150,"calories":460,"protein":22.0,"fat":20.0,"carbs":45.0,"fiber":0.5,"sodium":280,"allergens":["小麦","鸡蛋"],"risk_tags":["高油","高糖"],"price_range":"6.0-8.0","tags":["荤菜"]},
    {"name":"宫保鸡丁","category":"荤菜","serving_size":150,"calories":380,"protein":22.0,"fat":18.0,"carbs":22.0,"fiber":1.0,"sodium":320,"allergens":["花生","大豆"],"risk_tags":["高油","高盐"],"price_range":"5.0-7.0","tags":["荤菜"]},
    {"name":"水煮鱼","category":"荤菜","serving_size":200,"calories":420,"protein":30.0,"fat":25.0,"carbs":12.0,"fiber":1.5,"sodium":550,"allergens":["鱼"],"risk_tags":["高油","高盐"],"price_range":"8.0-12.0","tags":["荤菜","海鲜"]},
    {"name":"清蒸鱼","category":"荤菜","serving_size":200,"calories":260,"protein":42.0,"fat":8.0,"carbs":0.5,"fiber":0,"sodium":60,"allergens":["鱼"],"risk_tags":[],"price_range":"8.0-12.0","tags":["荤菜","海鲜","推荐"]},
    {"name":"糖醋排骨","category":"荤菜","serving_size":150,"calories":420,"protein":24.0,"fat":20.0,"carbs":38.0,"fiber":0.5,"sodium":280,"allergens":[],"risk_tags":["高油","高糖"],"price_range":"6.0-8.0","tags":["荤菜"]},
    {"name":"青椒肉丝","category":"荤菜","serving_size":150,"calories":260,"protein":18.0,"fat":14.0,"carbs":12.0,"fiber":1.5,"sodium":250,"allergens":[],"risk_tags":[],"price_range":"4.0-6.0","tags":["荤菜","推荐"]},
    {"name":"番茄炒蛋","category":"荤菜","serving_size":150,"calories":210,"protein":12.0,"fat":10.0,"carbs":14.0,"fiber":1.0,"sodium":180,"allergens":["鸡蛋"],"risk_tags":[],"price_range":"3.0-4.0","tags":["荤菜","推荐"]},
    {"name":"红烧鸡块","category":"荤菜","serving_size":180,"calories":380,"protein":30.0,"fat":22.0,"carbs":10.0,"fiber":0.5,"sodium":300,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"6.0-8.0","tags":["荤菜"]},
    {"name":"白切鸡","category":"荤菜","serving_size":180,"calories":320,"protein":40.0,"fat":18.0,"carbs":0,"fiber":0,"sodium":80,"allergens":[],"risk_tags":[],"price_range":"7.0-10.0","tags":["荤菜","推荐"]},
    {"name":"酱牛肉","category":"荤菜","serving_size":150,"calories":280,"protein":40.0,"fat":10.0,"carbs":2.0,"fiber":0,"sodium":450,"allergens":[],"risk_tags":["高盐"],"price_range":"8.0-12.0","tags":["荤菜","推荐"]},
    {"name":"干锅花菜（肉）","category":"荤菜","serving_size":180,"calories":280,"protein":14.0,"fat":18.0,"carbs":14.0,"fiber":3.0,"sodium":350,"allergens":[],"risk_tags":["高油"],"price_range":"5.0-7.0","tags":["荤菜"]},
    {"name":"酸菜鱼","category":"荤菜","serving_size":200,"calories":340,"protein":28.0,"fat":18.0,"carbs":12.0,"fiber":1.5,"sodium":500,"allergens":["鱼"],"risk_tags":["高油","高盐"],"price_range":"7.0-10.0","tags":["荤菜"]},
    {"name":"烤鸡腿","category":"荤菜","serving_size":180,"calories":420,"protein":38.0,"fat":28.0,"carbs":2.0,"fiber":0,"sodium":420,"allergens":[],"risk_tags":["高盐"],"price_range":"5.0-7.0","tags":["荤菜"]},
    {"name":"炸鸡腿","category":"荤菜","serving_size":180,"calories":520,"protein":32.0,"fat":38.0,"carbs":18.0,"fiber":1.0,"sodium":400,"allergens":["小麦","鸡蛋"],"risk_tags":["高油"],"price_range":"5.0-7.0","tags":["荤菜","小吃"]},
    {"name":"酱香肘子","category":"荤菜","serving_size":180,"calories":460,"protein":32.0,"fat":30.0,"carbs":4.0,"fiber":0.5,"sodium":580,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"8.0-12.0","tags":["荤菜"]},
    {"name":"回锅肉","category":"荤菜","serving_size":150,"calories":380,"protein":22.0,"fat":24.0,"carbs":8.0,"fiber":1.0,"sodium":420,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"5.0-7.0","tags":["荤菜"]},
    {"name":"京酱肉丝","category":"荤菜","serving_size":150,"calories":280,"protein":20.0,"fat":14.0,"carbs":16.0,"fiber":1.0,"sodium":380,"allergens":["大豆"],"risk_tags":["高盐"],"price_range":"5.0-7.0","tags":["荤菜"]},
    {"name":"土豆烧牛肉","category":"荤菜","serving_size":200,"calories":340,"protein":28.0,"fat":14.0,"carbs":22.0,"fiber":2.5,"sodium":350,"allergens":[],"risk_tags":["高盐"],"price_range":"7.0-10.0","tags":["荤菜"]},
    {"name":"萝卜牛腩","category":"荤菜","serving_size":200,"calories":260,"protein":26.0,"fat":12.0,"carbs":14.0,"fiber":2.5,"sodium":280,"allergens":[],"risk_tags":[],"price_range":"8.0-11.0","tags":["荤菜","推荐"]},
    {"name":"白灼虾","category":"荤菜","serving_size":200,"calories":180,"protein":36.0,"fat":2.0,"carbs":0.5,"fiber":0,"sodium":150,"allergens":["虾","海鲜"],"risk_tags":[],"price_range":"10.0-15.0","tags":["荤菜","海鲜","推荐"]},
    {"name":"椒盐虾","category":"荤菜","serving_size":180,"calories":260,"protein":28.0,"fat":12.0,"carbs":10.0,"fiber":1.0,"sodium":450,"allergens":["虾","海鲜"],"risk_tags":["高油","高盐"],"price_range":"9.0-13.0","tags":["荤菜","海鲜"]},
    {"name":"清蒸螃蟹","category":"荤菜","serving_size":200,"calories":220,"protein":38.0,"fat":4.0,"carbs":0.5,"fiber":0,"sodium":180,"allergens":["蟹","海鲜"],"risk_tags":[],"price_range":"12.0-18.0","tags":["荤菜","海鲜","推荐"]},
    {"name":"蒜蓉粉丝蒸扇贝","category":"荤菜","serving_size":200,"calories":200,"protein":22.0,"fat":5.0,"carbs":16.0,"fiber":1.5,"sodium":350,"allergens":["贝类","海鲜"],"risk_tags":["高盐"],"price_range":"10.0-14.0","tags":["荤菜","海鲜"]},
    {"name":"韭菜炒鸡蛋","category":"荤菜","serving_size":180,"calories":220,"protein":13.0,"fat":10.0,"carbs":14.0,"fiber":1.5,"sodium":200,"allergens":["鸡蛋"],"risk_tags":[],"price_range":"3.0-4.0","tags":["荤菜","推荐"]},
    {"name":"蒜苗炒肉","category":"荤菜","serving_size":180,"calories":280,"protein":18.0,"fat":16.0,"carbs":12.0,"fiber":2.0,"sodium":300,"allergens":[],"risk_tags":["高油"],"price_range":"4.5-6.0","tags":["荤菜"]},
    {"name":"清炒时蔬","category":"素菜","serving_size":200,"calories":80,"protein":3.0,"fat":5.0,"carbs":8.0,"fiber":4.0,"sodium":150,"allergens":[],"risk_tags":[],"price_range":"2.0-3.0","tags":["素菜","推荐"]},
    {"name":"凉拌黄瓜","category":"素菜","serving_size":180,"calories":50,"protein":2.0,"fat":2.5,"carbs":6.0,"fiber":2.0,"sodium":200,"allergens":[],"risk_tags":["高盐"],"price_range":"1.5-2.0","tags":["素菜","推荐"]},
    {"name":"蒜蓉西兰花","category":"素菜","serving_size":200,"calories":90,"protein":5.0,"fat":4.5,"carbs":10.0,"fiber":4.0,"sodium":120,"allergens":[],"risk_tags":[],"price_range":"2.5-3.5","tags":["素菜","推荐"]},
    {"name":"麻婆豆腐","category":"素菜","serving_size":180,"calories":220,"protein":14.0,"fat":15.0,"carbs":8.0,"fiber":1.5,"sodium":350,"allergens":["大豆"],"risk_tags":["高油","高盐"],"price_range":"3.0-4.0","tags":["素菜"]},
    {"name":"地三鲜","category":"素菜","serving_size":180,"calories":180,"protein":4.0,"fat":12.0,"carbs":14.0,"fiber":2.5,"sodium":280,"allergens":[],"risk_tags":["高油"],"price_range":"3.0-4.0","tags":["素菜"]},
    {"name":"酸辣土豆丝","category":"素菜","serving_size":180,"calories":160,"protein":2.5,"fat":8.0,"carbs":20.0,"fiber":2.0,"sodium":250,"allergens":[],"risk_tags":["高盐"],"price_range":"2.0-3.0","tags":["素菜"]},
    {"name":"干煸豆角","category":"素菜","serving_size":180,"calories":200,"protein":6.0,"fat":14.0,"carbs":12.0,"fiber":3.0,"sodium":280,"allergens":[],"risk_tags":["高油"],"price_range":"2.5-3.5","tags":["素菜"]},
    {"name":"香菇青菜","category":"素菜","serving_size":200,"calories":100,"protein":5.0,"fat":5.0,"carbs":12.0,"fiber":3.0,"sodium":180,"allergens":[],"risk_tags":[],"price_range":"2.5-3.5","tags":["素菜","推荐"]},
    {"name":"油焖茄子","category":"素菜","serving_size":180,"calories":180,"protein":3.0,"fat":14.0,"carbs":10.0,"fiber":2.5,"sodium":260,"allergens":[],"risk_tags":["高油"],"price_range":"2.5-3.5","tags":["素菜"]},
    {"name":"白灼生菜","category":"素菜","serving_size":200,"calories":70,"protein":3.0,"fat":4.0,"carbs":7.0,"fiber":3.0,"sodium":100,"allergens":[],"risk_tags":[],"price_range":"2.0-3.0","tags":["素菜","推荐"]},
    {"name":"虎皮青椒","category":"素菜","serving_size":180,"calories":120,"protein":2.5,"fat":8.0,"carbs":8.0,"fiber":2.0,"sodium":200,"allergens":[],"risk_tags":["高油"],"price_range":"2.0-3.0","tags":["素菜"]},
    {"name":"番茄炒豆腐","category":"素菜","serving_size":180,"calories":140,"protein":10.0,"fat":8.0,"carbs":8.0,"fiber":1.5,"sodium":200,"allergens":["大豆"],"risk_tags":[],"price_range":"2.5-3.5","tags":["素菜","推荐"]},
    {"name":"干锅包菜","category":"素菜","serving_size":180,"calories":120,"protein":3.0,"fat":8.0,"carbs":10.0,"fiber":2.5,"sodium":280,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"2.5-3.5","tags":["素菜"]},
    {"name":"手撕包菜","category":"素菜","serving_size":180,"calories":100,"protein":2.5,"fat":6.0,"carbs":8.0,"fiber":2.0,"sodium":250,"allergens":[],"risk_tags":["高盐"],"price_range":"2.5-3.5","tags":["素菜"]},
    {"name":"清炒豆芽","category":"素菜","serving_size":200,"calories":60,"protein":3.0,"fat":3.0,"carbs":5.0,"fiber":1.5,"sodium":200,"allergens":["大豆"],"risk_tags":["高盐"],"price_range":"1.5-2.5","tags":["素菜","推荐"]},
    {"name":"凉拌海带丝","category":"素菜","serving_size":180,"calories":55,"protein":2.5,"fat":2.0,"carbs":7.0,"fiber":3.0,"sodium":350,"allergens":[],"risk_tags":["高盐"],"price_range":"1.5-2.0","tags":["素菜","推荐"]},
    {"name":"腐竹炒木耳","category":"素菜","serving_size":180,"calories":150,"protein":6.0,"fat":10.0,"carbs":10.0,"fiber":3.0,"sodium":260,"allergens":["大豆"],"risk_tags":["高油"],"price_range":"2.5-3.5","tags":["素菜"]},
    {"name":"西蓝花炒胡萝卜","category":"素菜","serving_size":200,"calories":95,"protein":5.0,"fat":5.0,"carbs":10.0,"fiber":4.0,"sodium":130,"allergens":[],"risk_tags":[],"price_range":"2.5-3.5","tags":["素菜","推荐"]},
    {"name":"杂蔬沙拉","category":"素菜","serving_size":250,"calories":120,"protein":5.0,"fat":6.0,"carbs":12.0,"fiber":5.0,"sodium":150,"allergens":[],"risk_tags":[],"price_range":"4.0-6.0","tags":["素菜","推荐","减脂"]},
    {"name":"紫菜蛋花汤","category":"汤品","serving_size":300,"calories":60,"protein":4.0,"fat":2.5,"carbs":5.0,"fiber":1.0,"sodium":300,"allergens":["鸡蛋"],"risk_tags":["高盐"],"price_range":"1.5-2.0","tags":["汤品","推荐"]},
    {"name":"西红柿蛋汤","category":"汤品","serving_size":300,"calories":80,"protein":5.0,"fat":3.5,"carbs":7.0,"fiber":1.0,"sodium":280,"allergens":["鸡蛋"],"risk_tags":["高盐"],"price_range":"1.5-2.0","tags":["汤品"]},
    {"name":"玉米排骨汤","category":"汤品","serving_size":300,"calories":180,"protein":12.0,"fat":10.0,"carbs":12.0,"fiber":2.0,"sodium":150,"allergens":[],"risk_tags":[],"price_range":"3.0-4.0","tags":["汤品"]},
    {"name":"酸辣汤","category":"汤品","serving_size":300,"calories":150,"protein":6.0,"fat":8.0,"carbs":14.0,"fiber":1.5,"sodium":450,"allergens":["大豆"],"risk_tags":["高盐"],"price_range":"2.0-3.0","tags":["汤品"]},
    {"name":"小米粥","category":"汤品","serving_size":300,"calories":120,"protein":3.0,"fat":1.5,"carbs":24.0,"fiber":2.0,"sodium":10,"allergens":[],"risk_tags":[],"price_range":"1.0-1.5","tags":["汤品","推荐"]},
    {"name":"八宝粥","category":"汤品","serving_size":300,"calories":180,"protein":5.0,"fat":2.0,"carbs":36.0,"fiber":4.0,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"1.5-2.5","tags":["汤品","粗粮","推荐"]},
    {"name":"冬瓜排骨汤","category":"汤品","serving_size":300,"calories":140,"protein":10.0,"fat":7.0,"carbs":8.0,"fiber":1.5,"sodium":120,"allergens":[],"risk_tags":[],"price_range":"3.0-4.0","tags":["汤品","推荐"]},
    {"name":"豆浆（无糖）","category":"饮品","serving_size":300,"calories":90,"protein":7.0,"fat":3.0,"carbs":8.0,"fiber":2.0,"sodium":5,"allergens":["大豆"],"risk_tags":[],"price_range":"1.5-2.0","tags":["饮品","推荐"]},
    {"name":"银耳莲子汤","category":"汤品","serving_size":300,"calories":150,"protein":2.0,"fat":0.5,"carbs":35.0,"fiber":3.0,"sodium":10,"allergens":[],"risk_tags":["高糖"],"price_range":"2.0-3.0","tags":["汤品","甜点"]},
    {"name":"蒸蛋羹","category":"汤品","serving_size":200,"calories":140,"protein":9.0,"fat":6.0,"carbs":10.0,"fiber":0.5,"sodium":250,"allergens":["鸡蛋"],"risk_tags":["高盐"],"price_range":"2.0-3.0","tags":["汤品","推荐"]},
    {"name":"冬瓜丸子汤","category":"汤品","serving_size":300,"calories":200,"protein":15.0,"fat":10.0,"carbs":10.0,"fiber":1.5,"sodium":350,"allergens":["小麦"],"risk_tags":["高盐"],"price_range":"3.0-4.5","tags":["汤品"]},
    {"name":"海带排骨汤","category":"汤品","serving_size":300,"calories":240,"protein":18.0,"fat":14.0,"carbs":8.0,"fiber":2.5,"sodium":200,"allergens":[],"risk_tags":[],"price_range":"4.0-5.5","tags":["汤品","推荐"]},
    {"name":"烤冷面","category":"小吃","serving_size":250,"calories":400,"protein":12.0,"fat":14.0,"carbs":55.0,"fiber":2.0,"sodium":500,"allergens":["小麦","鸡蛋"],"risk_tags":["高油","高盐"],"price_range":"4.0-6.0","tags":["小吃"]},
    {"name":"章鱼小丸子","category":"小吃","serving_size":120,"calories":260,"protein":12.0,"fat":12.0,"carbs":28.0,"fiber":1.5,"sodium":380,"allergens":["章鱼","小麦","鸡蛋"],"risk_tags":["高油","高盐"],"price_range":"5.0-8.0","tags":["小吃","海鲜"]},
    {"name":"煎饼（甜）","category":"小吃","serving_size":150,"calories":380,"protein":10.0,"fat":12.0,"carbs":58.0,"fiber":2.0,"sodium":200,"allergens":["小麦"],"risk_tags":["高糖"],"price_range":"3.0-5.0","tags":["小吃"]},
    {"name":"炸串（蔬菜）","category":"小吃","serving_size":200,"calories":320,"protein":5.0,"fat":20.0,"carbs":30.0,"fiber":3.0,"sodium":400,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"5.0-8.0","tags":["小吃"]},
    {"name":"烤串（肉）","category":"小吃","serving_size":200,"calories":380,"protein":32.0,"fat":20.0,"carbs":6.0,"fiber":0.5,"sodium":450,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"6.0-10.0","tags":["小吃"]},
    {"name":"肉夹馍","category":"小吃","serving_size":200,"calories":480,"protein":25.0,"fat":18.0,"carbs":52.0,"fiber":2.0,"sodium":380,"allergens":["小麦"],"risk_tags":["高油"],"price_range":"5.0-7.0","tags":["小吃","主食"]},
    {"name":"关东煮（5串）","category":"小吃","serving_size":250,"calories":280,"protein":18.0,"fat":10.0,"carbs":28.0,"fiber":3.0,"sodium":480,"allergens":["大豆","小麦"],"risk_tags":["高盐"],"price_range":"10.0-15.0","tags":["小吃"]},
    {"name":"鸡肉串","category":"小吃","serving_size":150,"calories":260,"protein":28.0,"fat":14.0,"carbs":4.0,"fiber":0.5,"sodium":350,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"5.0-7.0","tags":["小吃"]},
    {"name":"羊肉串","category":"小吃","serving_size":150,"calories":320,"protein":24.0,"fat":22.0,"carbs":2.0,"fiber":0.5,"sodium":400,"allergens":[],"risk_tags":["高油","高盐"],"price_range":"6.0-9.0","tags":["小吃"]},
    {"name":"韭菜盒子","category":"小吃","serving_size":200,"calories":360,"protein":16.0,"fat":18.0,"carbs":38.0,"fiber":2.5,"sodium":380,"allergens":["小麦","鸡蛋"],"risk_tags":["高油","高盐"],"price_range":"4.0-6.0","tags":["小吃"]},
    {"name":"锅贴","category":"小吃","serving_size":250,"calories":480,"protein":22.0,"fat":18.0,"carbs":58.0,"fiber":2.0,"sodium":420,"allergens":["小麦"],"risk_tags":["高油"],"price_range":"6.0-9.0","tags":["小吃"]},
    {"name":"春卷","category":"小吃","serving_size":120,"calories":340,"protein":8.0,"fat":22.0,"carbs":28.0,"fiber":1.5,"sodium":250,"allergens":["小麦"],"risk_tags":["高油"],"price_range":"5.0-8.0","tags":["小吃"]},
    {"name":"奶茶（全糖）","category":"饮品","serving_size":500,"calories":350,"protein":5.0,"fat":10.0,"carbs":58.0,"fiber":1.0,"sodium":180,"allergens":["乳制品"],"risk_tags":["高糖","高盐"],"price_range":"8.0-15.0","tags":["饮品"]},
    {"name":"奶茶（三分糖）","category":"饮品","serving_size":500,"calories":220,"protein":5.0,"fat":10.0,"carbs":28.0,"fiber":1.0,"sodium":180,"allergens":["乳制品"],"risk_tags":["高盐"],"price_range":"8.0-15.0","tags":["饮品"]},
    {"name":"美式咖啡","category":"饮品","serving_size":350,"calories":5,"protein":0.3,"fat":0.2,"carbs":0.5,"fiber":0,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"12.0-20.0","tags":["饮品"]},
    {"name":"拿铁","category":"饮品","serving_size":350,"calories":180,"protein":8.0,"fat":8.0,"carbs":18.0,"fiber":0,"sodium":100,"allergens":["乳制品"],"risk_tags":[],"price_range":"15.0-25.0","tags":["饮品"]},
    {"name":"可乐","category":"饮品","serving_size":330,"calories":140,"protein":0,"fat":0,"carbs":35.0,"fiber":0,"sodium":15,"allergens":[],"risk_tags":["高糖"],"price_range":"3.0-5.0","tags":["饮品"]},
    {"name":"果汁（鲜榨）","category":"饮品","serving_size":300,"calories":120,"protein":1.0,"fat":0.5,"carbs":28.0,"fiber":2.0,"sodium":10,"allergens":[],"risk_tags":["高糖"],"price_range":"8.0-15.0","tags":["饮品","水果"]},
    {"name":"瓶装水","category":"饮品","serving_size":500,"calories":0,"protein":0,"fat":0,"carbs":0,"fiber":0,"sodium":2,"allergens":[],"risk_tags":[],"price_range":"1.0-2.0","tags":["饮品","推荐"]},
    {"name":"鲜榨豆浆","category":"饮品","serving_size":350,"calories":120,"protein":9.0,"fat":4.0,"carbs":12.0,"fiber":2.5,"sodium":10,"allergens":["大豆"],"risk_tags":[],"price_range":"2.0-3.0","tags":["饮品","推荐"]},
    {"name":"热牛奶","category":"饮品","serving_size":300,"calories":165,"protein":9.0,"fat":8.0,"carbs":12.0,"fiber":0,"sodium":120,"allergens":["乳制品"],"risk_tags":[],"price_range":"3.5-5.0","tags":["饮品","推荐"]},
    {"name":"酸奶","category":"饮品","serving_size":200,"calories":150,"protein":7.0,"fat":5.0,"carbs":20.0,"fiber":0,"sodium":80,"allergens":["乳制品"],"risk_tags":["高糖"],"price_range":"4.0-6.0","tags":["饮品","甜点"]},
    {"name":"无糖酸奶","category":"饮品","serving_size":200,"calories":100,"protein":8.0,"fat":4.0,"carbs":8.0,"fiber":0,"sodium":80,"allergens":["乳制品"],"risk_tags":[],"price_range":"4.5-6.5","tags":["饮品","推荐","减脂"]},
    {"name":"冰糖雪梨水","category":"饮品","serving_size":350,"calories":160,"protein":0.5,"fat":0.2,"carbs":40.0,"fiber":1.5,"sodium":10,"allergens":[],"risk_tags":["高糖"],"price_range":"5.0-7.0","tags":["饮品","甜点"]},
    {"name":"柠檬水","category":"饮品","serving_size":400,"calories":30,"protein":0.3,"fat":0.2,"carbs":8.0,"fiber":0.5,"sodium":5,"allergens":[],"risk_tags":[],"price_range":"3.0-5.0","tags":["饮品","推荐"]},
    {"name":"百香果蜂蜜水","category":"饮品","serving_size":400,"calories":180,"protein":1.0,"fat":0.5,"carbs":45.0,"fiber":5.0,"sodium":10,"allergens":[],"risk_tags":["高糖"],"price_range":"6.0-9.0","tags":["饮品","甜点"]},
    {"name":"香蕉奶昔","category":"饮品","serving_size":400,"calories":260,"protein":8.0,"fat":6.0,"carbs":48.0,"fiber":3.0,"sodium":50,"allergens":["乳制品"],"risk_tags":["高糖"],"price_range":"6.0-9.0","tags":["饮品","甜点"]},
    {"name":"芒果西米露","category":"饮品","serving_size":350,"calories":220,"protein":1.5,"fat":1.0,"carbs":55.0,"fiber":2.5,"sodium":10,"allergens":[],"risk_tags":["高糖"],"price_range":"7.0-10.0","tags":["饮品","甜点"]},
    {"name":"双皮奶","category":"饮品","serving_size":250,"calories":210,"protein":8.0,"fat":9.0,"carbs":28.0,"fiber":0,"sodium":70,"allergens":["乳制品","鸡蛋"],"risk_tags":["高糖"],"price_range":"8.0-12.0","tags":["饮品","甜点"]},
    {"name":"龟苓膏","category":"饮品","serving_size":300,"calories":70,"protein":0.5,"fat":0,"carbs":15.0,"fiber":1.0,"sodium":20,"allergens":[],"risk_tags":[],"price_range":"3.0-4.0","tags":["饮品","推荐"]},
    {"name":"布丁","category":"饮品","serving_size":200,"calories":180,"protein":4.0,"fat":6.0,"carbs":28.0,"fiber":0,"sodium":60,"allergens":["鸡蛋","乳制品"],"risk_tags":["高糖"],"price_range":"5.0-7.0","tags":["饮品","甜点"]},
    {"name":"苹果","category":"水果","serving_size":200,"calories":105,"protein":0.5,"fat":0.5,"carbs":28.0,"fiber":5.0,"sodium":2,"allergens":[],"risk_tags":[],"price_range":"3.0-5.0","tags":["水果","推荐"]},
    {"name":"香蕉","category":"水果","serving_size":150,"calories":138,"protein":1.5,"fat":0.5,"carbs":36.0,"fiber":3.5,"sodium":1,"allergens":[],"risk_tags":[],"price_range":"2.0-4.0","tags":["水果","推荐"]},
    {"name":"橙子","category":"水果","serving_size":200,"calories":98,"protein":1.5,"fat":0.5,"carbs":25.0,"fiber":4.0,"sodium":1,"allergens":[],"risk_tags":[],"price_range":"3.0-5.0","tags":["水果","推荐"]},
    {"name":"火龙果","category":"水果","serving_size":200,"calories":100,"protein":1.5,"fat":0.5,"carbs":25.0,"fiber":3.0,"sodium":2,"allergens":[],"risk_tags":[],"price_range":"5.0-8.0","tags":["水果"]},
    {"name":"蓝莓","category":"水果","serving_size":100,"calories":57,"protein":0.7,"fat":0.3,"carbs":14.5,"fiber":2.4,"sodium":1,"allergens":[],"risk_tags":[],"price_range":"10.0-20.0","tags":["水果","推荐"]},
    {"name":"草莓","category":"水果","serving_size":200,"calories":64,"protein":1.0,"fat":0.4,"carbs":14.0,"fiber":3.0,"sodium":2,"allergens":[],"risk_tags":[],"price_range":"8.0-15.0","tags":["水果","推荐"]},
    {"name":"葡萄","category":"水果","serving_size":200,"calories":86,"protein":1.0,"fat":0.4,"carbs":22.0,"fiber":1.5,"sodium":2,"allergens":[],"risk_tags":[],"price_range":"5.0-10.0","tags":["水果","推荐"]},
    {"name":"西瓜","category":"水果","serving_size":300,"calories":90,"protein":1.5,"fat":0.3,"carbs":22.0,"fiber":1.5,"sodium":3,"allergens":[],"risk_tags":["高糖"],"price_range":"2.0-4.0","tags":["水果"]},
    {"name":"柚子","category":"水果","serving_size":250,"calories":105,"protein":1.5,"fat":0.4,"carbs":26.0,"fiber":5.0,"sodium":2,"allergens":[],"risk_tags":[],"price_range":"4.0-6.0","tags":["水果","推荐"]},
    {"name":"梨子","category":"水果","serving_size":200,"calories":110,"protein":0.8,"fat":0.4,"carbs":28.0,"fiber":4.5,"sodium":2,"allergens":[],"risk_tags":[],"price_range":"3.0-5.0","tags":["水果","推荐"]},
    {"name":"猕猴桃","category":"水果","serving_size":200,"calories":120,"protein":1.6,"fat":0.5,"carbs":29.0,"fiber":6.0,"sodium":3,"allergens":["猕猴桃"],"risk_tags":[],"price_range":"5.0-8.0","tags":["水果","推荐"]},
    {"name":"火龙果（白心）","category":"水果","serving_size":200,"calories":94,"protein":1.5,"fat":0.3,"carbs":22.0,"fiber":3.5,"sodium":0,"allergens":[],"risk_tags":[],"price_range":"5.0-7.0","tags":["水果","推荐"]},
    {"name":"芒果","category":"水果","serving_size":200,"calories":140,"protein":0.8,"fat":0.4,"carbs":35.0,"fiber":1.5,"sodium":2,"allergens":["芒果"],"risk_tags":["高糖"],"price_range":"6.0-9.0","tags":["水果"]},
    {"name":"山竹","category":"水果","serving_size":200,"calories":130,"protein":1.5,"fat":0.6,"carbs":30.0,"fiber":2.0,"sodium":2,"allergens":[],"risk_tags":["高糖"],"price_range":"12.0-18.0","tags":["水果"]},
    {"name":"榴莲","category":"水果","serving_size":200,"calories":280,"protein":3.5,"fat":10.0,"carbs":38.0,"fiber":3.5,"sodium":10,"allergens":[],"risk_tags":["高糖"],"price_range":"18.0-28.0","tags":["水果"]},
]


class NutritionDatabase:
    def __init__(self):
        self._food_items: List[FoodItem] = []
        self._name_index: Dict[str, List[int]] = {}
        self._category_index: Dict[str, List[int]] = {}
        self._allergen_index: Dict[str, List[int]] = {}
        self._risk_index: Dict[str, List[int]] = {}
        self._load_database()

    def _load_database(self):
        try:
            for item_dict in FOOD_DATABASE:
                item = FoodItem(**item_dict)
                idx = len(self._food_items)
                self._food_items.append(item)
                self._name_index.setdefault(item.name, []).append(idx)
                self._category_index.setdefault(item.category, []).append(idx)
                for allergen in item.allergens:
                    self._allergen_index.setdefault(allergen, []).append(idx)
                for risk in item.risk_tags:
                    self._risk_index.setdefault(risk, []).append(idx)
        except Exception as e:
            raise DatabaseError(f"加载食物营养数据库失败: {e}")

    def search_by_name(self, keyword: str) -> List[FoodItem]:
        results = []
        keyword = keyword.strip()
        if not keyword:
            return results
        for item in self._food_items:
            if keyword in item.name or item.name in keyword:
                results.append(item)
        return results

    def exact_match(self, name: str) -> Optional[FoodItem]:
        name = name.strip()
        if name in self._name_index:
            idx = self._name_index[name][0]
            return self._food_items[idx]
        return None

    def fuzzy_search(self, query: str, top_k: int = 5) -> List[FoodItem]:
        query = query.strip()
        if not query:
            return []
        scored_items: List[Tuple[float, FoodItem]] = []
        for item in self._food_items:
            score = 0.0
            if query == item.name: score += 100.0
            elif query in item.name: score += 50.0
            elif any(kw in item.name for kw in query): score += 20.0
            if score > 0:
                if item.category in query: score += 5.0
                scored_items.append((score, item))
        scored_items.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored_items[:top_k]]

    def get_by_category(self, category: str) -> List[FoodItem]:
        indices = self._category_index.get(category, [])
        return [self._food_items[i] for i in indices]

    def get_by_allergen(self, allergen: str) -> List[FoodItem]:
        indices = self._allergen_index.get(allergen, [])
        return [self._food_items[i] for i in indices]

    def get_by_risk(self, risk_tag: str) -> List[FoodItem]:
        indices = self._risk_index.get(risk_tag, [])
        return [self._food_items[i] for i in indices]

    def filter_safe_items(self, category: Optional[str] = None,
                          exclude_allergens: Optional[List[str]] = None,
                          exclude_risks: Optional[List[str]] = None) -> List[FoodItem]:
        exclude_allergens = exclude_allergens or []
        exclude_risks = exclude_risks or []
        results = []
        for item in self._food_items:
            if category and item.category != category:
                continue
            if any(a in item.allergens for a in exclude_allergens):
                continue
            if any(r in item.risk_tags for r in exclude_risks):
                continue
            results.append(item)
        return results

    def get_all_categories(self) -> List[str]:
        return list(self._category_index.keys())

    def get_all_allergens(self) -> List[str]:
        return list(self._allergen_index.keys())

    def get_all_risk_tags(self) -> List[str]:
        return list(self._risk_index.keys())

    def get_item_count(self) -> int:
        return len(self._food_items)

    def get_stats(self) -> Dict:
        stats = {"total": len(self._food_items), "by_category": {}}
        for cat, indices in self._category_index.items():
            stats["by_category"][cat] = len(indices)
        return stats

    def export_to_csv(self, filepath: str):
        try:
            with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["name", "category", "serving_size", "calories", "protein",
                                 "fat", "carbs", "fiber", "sodium", "allergens", "risk_tags",
                                 "price_range", "tags"])
                for item in self._food_items:
                    writer.writerow([
                        item.name, item.category, item.serving_size, item.calories,
                        item.protein, item.fat, item.carbs, item.fiber, item.sodium,
                        "|".join(item.allergens), "|".join(item.risk_tags),
                        item.price_range, "|".join(item.tags)
                    ])
        except Exception as e:
            raise DatabaseError(f"导出 CSV 失败: {e}")

    def import_from_csv(self, filepath: str):
        try:
            with open(filepath, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    item = FoodItem(
                        name=row["name"],
                        category=row["category"],
                        serving_size=int(row["serving_size"]),
                        calories=int(row["calories"]),
                        protein=float(row["protein"]),
                        fat=float(row["fat"]),
                        carbs=float(row["carbs"]),
                        fiber=float(row.get("fiber", 0)),
                        sodium=int(row.get("sodium", 0)),
                        allergens=row.get("allergens", "").split("|") if row.get("allergens") else [],
                        risk_tags=row.get("risk_tags", "").split("|") if row.get("risk_tags") else [],
                        price_range=row.get("price_range", ""),
                        tags=row.get("tags", "").split("|") if row.get("tags") else [],
                    )
                    idx = len(self._food_items)
                    self._food_items.append(item)
                    self._name_index.setdefault(item.name, []).append(idx)
                    self._category_index.setdefault(item.category, []).append(idx)
                    for a in item.allergens:
                        self._allergen_index.setdefault(a, []).append(idx)
                    for r in item.risk_tags:
                        self._risk_index.setdefault(r, []).append(idx)
        except Exception as e:
            raise DatabaseError(f"导入 CSV 失败: {e}")

    def save_to_json(self, filepath: str):
        try:
            data = [item.to_dict() for item in self._food_items]
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise DatabaseError(f"保存 JSON 失败: {e}")

    def load_from_json(self, filepath: str):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._food_items = []
            self._name_index.clear()
            self._category_index.clear()
            self._allergen_index.clear()
            self._risk_index.clear()
            for item_dict in data:
                item = FoodItem(**item_dict)
                idx = len(self._food_items)
                self._food_items.append(item)
                self._name_index.setdefault(item.name, []).append(idx)
                self._category_index.setdefault(item.category, []).append(idx)
                for a in item.allergens:
                    self._allergen_index.setdefault(a, []).append(idx)
                for r in item.risk_tags:
                    self._risk_index.setdefault(r, []).append(idx)
        except Exception as e:
            raise DatabaseError(f"加载 JSON 失败: {e}")