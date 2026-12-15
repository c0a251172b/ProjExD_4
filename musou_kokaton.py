import math
import os
import random
import sys
import time
import pygame as pg


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


def calc_orientation(org: pg.Rect, dst: pg.Rect) -> tuple[float, float]:
    """
    orgから見て，dstがどこにあるかを計算し，方向ベクトルをタプルで返す
    引数1 org：爆弾SurfaceのRect
    引数2 dst：こうかとんSurfaceのRect
    戻り値：orgから見たdstの方向ベクトルを表すタプル
    """
    x_diff, y_diff = dst.centerx-org.centerx, dst.centery-org.centery
    norm = math.sqrt(x_diff**2+y_diff**2)
    return x_diff/norm, y_diff/norm


class Bird(pg.sprite.Sprite):
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -1),
        pg.K_DOWN: (0, +1),
        pg.K_LEFT: (-1, 0),
        pg.K_RIGHT: (+1, 0),
    }

    def __init__(self, num: int, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 xy：こうかとん画像の位置座標タプル
        """
        super().__init__()
        img0 = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん
        self.imgs = {
            (+1, 0): img,  # 右
            (+1, -1): pg.transform.rotozoom(img, 45, 0.9),  # 右上
            (0, -1): pg.transform.rotozoom(img, 90, 0.9),  # 上
            (-1, -1): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
            (-1, 0): img0,  # 左
            (-1, +1): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
            (0, +1): pg.transform.rotozoom(img, -90, 0.9),  # 下
            (+1, +1): pg.transform.rotozoom(img, -45, 0.9),  # 右下
        }
        self.dire = (+1, 0)
        self.image = self.imgs[self.dire]
        self.rect = self.image.get_rect()
        self.rect.center = xy
        self.speed = 10
        self.state = "normal"  # 追加：状態（"normal" or "hyper"）
        self.hyper_life = 0    # 追加：無敵状態の発動時間

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.image = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.image, self.rect)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rect.move_ip(self.speed*sum_mv[0], self.speed*sum_mv[1])
        if check_bound(self.rect) != (True, True):
            self.rect.move_ip(-self.speed*sum_mv[0], -self.speed*sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.dire = tuple(sum_mv)
        self.image = self.imgs[self.dire]  # 変更：静止中も元の画像をベースにする
        if self.state == "hyper":  # 追加：無敵状態の処理
            self.image = pg.transform.laplacian(self.image)
            self.hyper_life -= 1
            if self.hyper_life < 0:
                self.state = "normal"
        screen.blit(self.image, self.rect)


class Bomb(pg.sprite.Sprite):
    """
    爆弾に関するクラス
    """
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255), (0, 255, 255)]

    def __init__(self, emy: "Enemy", bird: Bird):
        """
        爆弾円Surfaceを生成する
        引数1 emy：爆弾を投下する敵機
        引数2 bird：攻撃対象のこうかとん
        """
        super().__init__()
        rad = random.randint(10, 50)  # 爆弾円の半径：10以上50以下の乱数
        self.image = pg.Surface((2*rad, 2*rad))
        color = random.choice(__class__.colors)  # 爆弾円の色：クラス変数からランダム選択
        pg.draw.circle(self.image, color, (rad, rad), rad)
        self.image.set_colorkey((0, 0, 0))
        self.rect = self.image.get_rect()
        # 爆弾を投下するemyから見た攻撃対象のbirdの方向を計算
        self.vx, self.vy = calc_orientation(emy.rect, bird.rect)
        self.rect.centerx = emy.rect.centerx
        self.rect.centery = emy.rect.centery+emy.rect.height//2
        self.speed = 6
        self.state = "active"  # 追加機能3：爆弾の初期状態

    def update(self):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        self.rect.move_ip(self.speed*self.vx, self.speed*self.vy)
        if check_bound(self.rect) != (True, True):
            self.kill()

class Shield(pg.sprite.Sprite):
    """
    防御壁に関するクラス
    """
    def __init__(self, bird: Bird, life: int):
        super().__init__()
        self.image = pg.Surface((20, bird.rect.height*2), pg.SRCALPHA)
        self.image.fill((0, 0, 255))
        self.vx, self.vy = bird.dire
        angle = math.degrees(math.atan2(-self.vy, self.vx))
        self.image = pg.transform.rotozoom(self.image, angle, 1.0)
        self.rect = self.image.get_rect()
        self.rect.centerx = bird.rect.centerx + bird.rect.width*self.vx
        self.rect.centery = bird.rect.centery + bird.rect.height*self.vy
        self.life = life

    def update(self):
        self.life -= 1
        if self.life < 0:
            self.kill()

class Beam(pg.sprite.Sprite):
    """
    ビームに関するクラス
    """
    def __init__(self, bird: Bird, angle0: float = 0):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん
        """
        super().__init__()
        self.vx, self.vy = bird.dire
        angle = math.degrees(math.atan2(-self.vy, self.vx)) + angle0  # 基本角度に指定角度angle0を加算
        self.image = pg.transform.rotozoom(pg.image.load(f"fig/beam.png"), angle, 1.0)
        self.vx = math.cos(math.radians(angle))
        self.vy = -math.sin(math.radians(angle))
        self.rect = self.image.get_rect()
        self.rect.centery = bird.rect.centery+bird.rect.height*self.vy
        self.rect.centerx = bird.rect.centerx+bird.rect.width*self.vx
        self.speed = 10

    def update(self):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        self.rect.move_ip(self.speed*self.vx, self.speed*self.vy)
        if check_bound(self.rect) != (True, True):
            self.kill()

class NeoBeam:
    """
    弾幕（複数方向ビーム）に関するクラス
    """
    def __init__(self, bird: Bird, num: int):
        """
        弾幕の初期設定を行う
        引数1 bird：ビームを放つこうかとん
        引数2 num：一度に発射するビーム数
        """
        self.bird = bird
        self.num = num

    def gen_beams(self) -> list[Beam]:
        """
        -50度～+50度の範囲で指定ビーム数のBeamインスタンスを生成しリストで返す
        """
        step = 100 // (self.num - 1) # 全体の角度幅100度を「ビームの本数-1」で割って角度の間隔を求める
        return [Beam(self.bird, angle) for angle in range(-50, +51, step)]  # +50度まで含めるため上限は51

class Explosion(pg.sprite.Sprite):
    """
    爆発に関するクラス
    """
    def __init__(self, obj: "Bomb|Enemy", life: int):
        """
        爆弾が爆発するエフェクトを生成する
        引数1 obj：爆発するBombまたは敵機インスタンス
        引数2 life：爆発時間
        """
        super().__init__()
        img = pg.image.load(f"fig/explosion.gif")
        self.imgs = [img, pg.transform.flip(img, 1, 1)]
        self.image = self.imgs[0]
        self.rect = self.image.get_rect(center=obj.rect.center)
        self.life = life

    def update(self):
        """
        爆発時間を1減算した爆発経過時間_lifeに応じて爆発画像を切り替えることで
        爆発エフェクトを表現する
        """
        self.life -= 1
        self.image = self.imgs[self.life//10%2]
        if self.life < 0:
            self.kill()

#追加機能２
class Gravity(pg.sprite.Sprite):
    """
    重力場に関するクラス
    """

    def __init__(self, life: int):
        """
        重力場のSurfaceを生成する
        引数 life：重力場の持続時間
        """
        super().__init__()
        self.image = pg.Surface((WIDTH, HEIGHT)) # 画面全体と同じ大きさのSurfaceを作成
        pg.draw.rect(self.image, (0,0,0), (0,0,WIDTH,HEIGHT)) # 黒色の四角形を描画
        self.image.set_alpha(100) # 透明度を設定して半透明にする
        self.rect = self.image.get_rect() # 重力場の当たり判定を設定
        self.life = life # 重力場の持続時間を設定

    def update(self):
        """
        重力場の持続時間を減らし、時間がなくなったら消去する
        """

        self.life -= 1 # 持続時間を1フレームずつ減らす
        if self.life < 0: # 持続時間がなくなったら重力場を消す
            self.kill()

class Enemy(pg.sprite.Sprite):
    """
    敵機に関するクラス
    """
    imgs = [pg.image.load(f"fig/alien{i}.png") for i in range(1, 4)]

    def __init__(self):
        super().__init__()
        self.image = pg.transform.rotozoom(random.choice(__class__.imgs), 0, 0.8)
        self.rect = self.image.get_rect()
        self.rect.center = random.randint(0, WIDTH), 0
        self.vx, self.vy = 0, +6
        self.bound = random.randint(50, HEIGHT//2)  # 停止位置
        self.state = "down"  # 降下状態or停止状態
        self.interval = random.randint(50, 300)  # 爆弾投下インターバル

    def update(self):
        """
        敵機を速度ベクトルself.vyに基づき移動（降下）させる
        ランダムに決めた停止位置_boundまで降下したら，_stateを停止状態に変更する
        引数 screen：画面Surface
        """
        if self.rect.centery > self.bound:
            self.vy = 0
            self.state = "stop"
        self.rect.move_ip(self.vx, self.vy)


class Score:
    """
    打ち落とした爆弾，敵機の数をスコアとして表示するクラス
    爆弾：1点
    敵機：10点
    """
    def __init__(self):
        self.font = pg.font.Font(None, 50)
        self.color = (0, 0, 255)
        self.value = 0
        self.image = self.font.render(f"Score: {self.value}", 0, self.color)
        self.rect = self.image.get_rect()
        self.rect.center = 100, HEIGHT-50

    def update(self, screen: pg.Surface):
        self.image = self.font.render(f"Score: {self.value}", 0, self.color)
        screen.blit(self.image, self.rect)

class Life:
    """
    残機数（ライフ）を表示するクラス
    """
    def __init__(self, num: int = 3):
        self.num = num
        self.image = pg.Surface((40, 40), pg.SRCALPHA)
        points = [
            (
                16 * math.sin(t / 100) ** 3 + 20,
                -(13 * math.cos(t / 100) - 5 * math.cos(2 * t / 100) - 2 * math.cos(3 * t / 100) - math.cos(4 * t / 100)) + 20,
            )
            for t in range(0, 628)
        ]
        pg.draw.polygon(self.image, (255, 0, 0), points)

    def update(self, screen: pg.Surface):
        for i in range(self.num):
            rect = self.image.get_rect()
            rect.center = (WIDTH - 50 - i * 50, HEIGHT - 50)
            screen.blit(self.image, rect)

# 追加機能3：電磁パルス（EMP）
class EMP:
    """
    電磁パルス発動時に存在する敵機と爆弾を無効化するクラス
    """
    COST = 20  # 電磁パルスの消費スコア

    def __init__(
        self,
        emys: pg.sprite.Group,
        bombs: pg.sprite.Group,
        screen: pg.Surface,
    ) -> None:
        """
        敵機の爆弾投下を停止し、爆弾を無効化する
        引数1 emys：敵機のグループ
        引数2 bombs：爆弾のグループ
        引数3 screen：画面Surface
        """
        # 敵機の無効化
        for emy in emys:
            if emy.interval != math.inf:
                emy.interval = math.inf  # 爆弾投下間隔を無限大にする
                emy.image = pg.transform.laplacian(emy.image)

        # 爆弾の無効化
        for bomb in bombs:
            if bomb.state == "active":
                bomb.speed /= 2  # 爆弾の速度を半分にする
                bomb.state = "inactive"  # 爆弾を無効状態にする

        # 半透明の黄色い画面を作成する
        self.image = pg.Surface(screen.get_size())
        self.image.fill((255, 255, 0))
        self.image.set_alpha(128)

        # 現在時刻から0.05秒後を表示終了時刻にする
        self.end_time = pg.time.get_ticks() + 50

    def draw(self, screen: pg.Surface) -> None:
        """
        画面全体に半透明の黄色い矩形を0.05秒間表示する
        引数 screen：画面Surface
        """
        if pg.time.get_ticks() < self.end_time:
            screen.blit(self.image, (0, 0))


def main():
    pg.display.set_caption("真！こうかとん無双")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load(f"fig/pg_bg.jpg")
    score = Score()
    emp = None  # 追加機能3：電磁パルスの初期状態

    life = Life(3)

    bird = Bird(3, (900, 400))
    bombs = pg.sprite.Group()
    beams = pg.sprite.Group()
    shields = pg.sprite.Group()
    exps = pg.sprite.Group()
    emys = pg.sprite.Group()

    gravities = pg.sprite.Group() # 重力場を管理するグループを作成

    tmr = 0
    clock = pg.time.Clock()
    while True:
        key_lst = pg.key.get_pressed()
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return 0
            if event.type == pg.KEYDOWN and event.key == pg.K_SPACE:
                if key_lst[pg.K_LSHIFT]:  # 左Shiftキーを押しながらスペースキーで弾幕発射
                    beams.add(NeoBeam(bird, 5).gen_beams())
                else:  # 通常時は正面に1発のみ発射
                    beams.add(Beam(bird))


            if event.type == pg.KEYDOWN and event.key == pg.K_s:
                if score.value > 50 and len(shields) == 0:
                    shields.add(Shield(bird, 400))
                    score.value -= 50

            if event.type == pg.KEYDOWN and event.key == pg.K_RSHIFT:
                if score.value > 100:
                    bird.state = "hyper"
                    bird.hyper_life = 500
                    score.value -= 100

            if event.type == pg.KEYDOWN and event.key == pg.K_RETURN:
                if score.value > 200 and len(gravities) == 0:
                    score.value -= 200
                    gravities.add(Gravity(400))

            if event.type == pg.KEYDOWN and event.key == pg.K_e:
                if score.value > EMP.COST:
                    emp = EMP(emys, bombs, screen)
                    score.value -= EMP.COST
        screen.blit(bg_img, [0, 0])

        if tmr%200 == 0:  # 200フレームに1回，敵機を出現させる
            emys.add(Enemy())

        for emy in emys:
            if emy.state == "stop" and tmr%emy.interval == 0:
                # 敵機が停止状態に入ったら，intervalに応じて爆弾投下
                bombs.add(Bomb(emy, bird))

        gravities.update() # 重力場の持続時間を更新

        gravity_enemies = pg.sprite.groupcollide(gravities, emys, False, True) # 重力場と敵機の衝突を判定し、接触した敵機を消す
        for gravity, enemies in gravity_enemies.items(): # 消去した敵機に爆発エフェクトを追加
            for emy in enemies:
                exps.add(Explosion(emy, 100))

        gravity_bombs = pg.sprite.groupcollide(gravities, bombs, False, True) # 重力場と爆弾の衝突を判定し、接触した爆弾を消す
        for gravity, bomb_list in gravity_bombs.items(): # 消去した爆弾に爆発エフェクトを追加
            for bomb in bomb_list:
                exps.add(Explosion(bomb, 50))

        for emy in pg.sprite.groupcollide(emys, beams, True, True).keys():  # ビームと衝突した敵機リスト
            exps.add(Explosion(emy, 100))  # 爆発エフェクト
            score.value += 10  # 10点アップ
            bird.change_img(6, screen)  # こうかとん喜びエフェクト

        for bomb in pg.sprite.groupcollide(bombs, beams, True, True).keys():  # ビームと衝突した爆弾リスト
            # 追加機能3：無効化された爆弾は爆発せずに消滅する
            if bomb.state == "inactive":
                continue

            exps.add(Explosion(bomb, 50))  # 爆発エフェクト
            score.value += 1  # 1点アップ

        pg.sprite.groupcollide(bombs, shields, True, False)

        for bomb in pg.sprite.spritecollide(bird, bombs, True):  # こうかとんと衝突した爆弾リスト
            if bird.state == "hyper":  # 追加：無敵状態の時
                exps.add(Explosion(bomb, 50))  # 爆発エフェクト
                score.value += 1  # 1点アップ
            else:  # 通常時
                life.num -= 1  # ← 残機を1減らす
                if life.num <= 0:  # ← 残機が0以下になったらゲームオーバー
                    bird.change_img(8, screen)  # こうかとん悲しみエフェクト
                    score.update(screen)
                    life.update(screen)
                    pg.display.update()
                    time.sleep(2)
                    return

        bird.update(key_lst, screen)
        beams.update()
        beams.draw(screen)
        shields.update()
        shields.draw(screen)
        emys.update()
        emys.draw(screen)
        bombs.update()
        bombs.draw(screen)
        exps.update()
        exps.draw(screen)

        gravities.draw(screen) # 重力場を画面に表示

        score.update(screen)

        # 追加機能3：電磁パルスの発動演出を描画する
        if emp is not None:
            emp.draw(screen)

        life.update(screen)
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()