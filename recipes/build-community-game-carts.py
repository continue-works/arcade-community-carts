#!/usr/bin/env python3
"""从固定上游和 Dash 实际截图制作四张随附游戏 Cart 及 Registry v2。"""
import argparse
import hashlib
import json
import io
import shutil
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GAMES = [
    dict(slug="tobu-tobu-girl-deluxe", capture="tobu", title="Tobu Tobu Girl Deluxe", platform="gbc", version="1.0.0", author="Tangram Games; potato-tan", license="MIT AND CC-BY-4.0", rom="tobudx.gb", original="tobudx.gb", repo="SimonLarsen/tobutobugirl-dx", source="tobutobugirl-dx-master", homepage="https://tangramgames.dk/tobutobugirldx/", summary="踩着敌人向上跳，找回飞走的小猫，挑战更快的通关时间。", english="Bounce upwards, rescue your floating cat, and beat the clock in a colourful handheld platformer.", genre="Platformer", players="1", year="2019", controls="方向键移动，A 向上助推，B 向下冲刺；踩中敌人补充能量。", frames=[1800,3000,3599]),
    dict(slug="super-tilt-bro", capture="tilt", title="Super Tilt Bro.", platform="nes", version="1.1.0", author="Sylvain Gadrat and contributors", license="WTFPL", rom="super-tilt-bro-1.1.nes", original="super-tilt-bro-1.1.nes", repo="sgadrat/super-tilt-bro", source="super-tilt-bro-1.1", homepage="https://sgadrat.itch.io/super-tilt-bro", summary="在小小的竞技场里跳跃与对抗，和朋友来一场同屏双人较量。", english="Jump into a compact arena and challenge a friend in a local two-player platform fighter.", genre="Fighting", players="1–2", year=None, controls="方向键左右移动，上跳跃，下防御；A 攻击，B 特殊招式。Options 中将 PLAYER 2 设为 HUMAN，再按 Start；两个手柄分别控制两位玩家。", frames=[220,3000,3599]),
    dict(slug="miniplanets-remix", capture="miniplanets", title="Miniplanets REMIX", platform="md", version="1.0.4", author="Javier Degirolmo (Sik)", license="Zlib", rom="miniplanets-remix-rev04.bin", original="miniplanets-master/Miniplanets REMIX Ver (REV04).bin", repo="sikthehedgehog/miniplanets", source="miniplanets-master", homepage="https://sik.itch.io/miniplanets", summary="绕着小行星探索与跳跃，收集钥匙和水晶，救回被困的孩子们。", english="Explore tiny wrapping planets, collect keys and crystals, and rescue Qisha's children.", genre="Platformer", players="1", year="2016", controls="方向键移动，A、B 或 C 跳跃，Start 开始或暂停。", frames=[600,900,1800]),
    dict(slug="2048-advance", capture="2048", title="2048 Advance", platform="gba", version="1.3.1", author="Basil Termini; Carsten Teibes", license="CC0-1.0 AND MIT AND ISC AND MPL-2.0", rom="2048.gba", original="2048.gba", repo="Paperdomo101/2048-GBA", source="2048-GBA-main", homepage="https://basil-termini.itch.io/2048-advance", summary="用方向键合并相同数字，向 2048 前进，随时保存这一局的进度。", english="Merge matching tiles with the directional pad, reach 2048, and save your board for later.", genre="Puzzle", players="1", year="2024", controls="方向键推动数字，Start 保存当前棋盘，Select 开始新一局。", frames=[600,900,1800]),
]


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def text(value):
    return json.dumps(value, ensure_ascii=False)


def immutable(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise ValueError(f"不能覆盖已发布字节：{path}")
    path.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--version", default="1.0.1")
    parser.add_argument("--registry-only", action="store_true")
    args = parser.parse_args()
    upstream = args.work / "upstream"
    cli = ROOT / "target/debug/continue-cart"
    base = "https://raw.githubusercontent.com/continue-works/arcade-community-carts/main/"
    previous_details = {}
    if (args.registry / "registry.json").is_file():
        previous_index = json.loads((args.registry / "registry.json").read_bytes())
        for entry in previous_index["carts"]:
            previous_details[entry["cart_id"]] = json.loads((args.registry / entry["detail"]["url"]).read_bytes())
    pins, listing = [], []
    rust = "// 四张跨平台随附游戏；固定摘要见 config/bundled-game-carts.json。\npub(super) const BYTES: &[(&str, &[u8])] = &[\n"
    for game in GAMES:
        slug, title = game["slug"], game["title"]
        cart_id = f"org.continue.community.games.{slug}"
        source = ROOT / "carts/community" / slug
        resource = source / "game"
        media = resource / "media"
        media.mkdir(parents=True, exist_ok=True)
        (source / "LICENSES").mkdir(exist_ok=True)
        rom = (resource / game["rom"]).read_bytes() if args.registry_only else (upstream / game["original"]).read_bytes()
        if not args.registry_only:
            rom = (upstream / game["original"]).read_bytes()
            (resource / game["rom"]).write_bytes(rom)
            for index, frame in enumerate(game["frames"]):
                shutil.copyfile(args.work / "validation" / game["capture"] / f"frame-{frame}.png", media / f"screenshot-{index+1}.png")
            # 封面由独立 SVG 配方制作；重打包不再生成临时截图拼版。
            artwork = json.loads((source / "artwork/provenance.json").read_bytes())
            for role, output in artwork["outputs"].items():
                if digest((source / output["path"]).read_bytes()) != output["sha256"]:
                    raise ValueError(f"封面与来源记录不一致：{slug}/{role}")
            licenses = source / "LICENSES"
            original = upstream / game["source"] / ("LICENSE.txt" if game["platform"]=="md" else "LICENSE")
            shutil.copyfile(original, licenses / ("game-CC0.txt" if game["platform"]=="gba" else "game.txt"))
            if game["platform"]=="gbc":
                shutil.copyfile(upstream / "licenses/CC-BY-4.0.txt", licenses / "CC-BY-4.0.txt")
            if game["platform"]=="md":
                shutil.copyfile(upstream / "licenses/Sona-Zlib.txt", licenses / "Sona-Zlib.txt")
            if game["platform"]=="gba":
                for item in ["maxmod.txt", "libtonc-MIT.txt", "MPL-2.0.txt"]:
                    shutil.copyfile(upstream / "licenses" / item, licenses / item)
                (source / "third-party-source").mkdir(exist_ok=True)
                shutil.copyfile(upstream / "licenses/devkitarm-crt0.s", source / "third-party-source/gba_crt0.s")
            extra = "\n本包采用作者 1.1 正式标签构建的离线版本，无联网功能；内容与 2.x 版不同。双人游玩需要在游戏 Options 中选择 HUMAN。\n" if game["platform"]=="nes" else ""
            (source / "README.md").write_text(f"# {title}\n\n{game['summary']}\n\n安装后，游戏会出现在当前游戏库，随附封面、截图和游戏资料一同导入。选择游戏即可开始；需要设备上已提供对应平台的运行核心。\n\n{game['controls']}\n\nContinue 的保存和继续游玩可独立于游戏内保存使用。资料导入后可自行修改；卸载卡带不会删除已导入的游戏、资料和游玩记录。{extra}")
            credits = f"# 署名与来源\n\n原作：{title}\n作者：{game['author']}\n原作页面：{game['homepage']}\n源码：https://github.com/{game['repo']}\n\nContinue 负责 Cart 整理、中文简介、操作说明和展示排版。游戏 ROM 未修改。随附截图由 Continue Dash 运行游戏后直接捕获，游戏画面权利仍归原作者。原作者未被声明为 Continue 的合作方或背书方。\n\n许可：{game['license']}。完整文本见 LICENSES。\n"
            if game["platform"]=="gbc":
                credits += "\n代码：Tangram Games，MIT。图像、文字、声音和音乐：CC BY 4.0（https://creativecommons.org/licenses/by/4.0/）。音乐：potato-tan（https://potatotan.bandcamp.com/album/tobu-tobu-girl-deluxe-ost）。封面和图标采用原作仓库中的像素美术；ROM 和原始截图未改动。\n"
            if game["platform"]=="md":
                credits += "\nSona 声音驱动：© 2021–2022 Javier Degirolmo，zlib，https://www.arkagis.com/sona/。完整声明见 LICENSES/Sona-Zlib.txt。\n"
            if game["platform"]=="gba":
                credits += "\n原版 2048：Gabriele Cirulli。GBA 代码、图像与音效：Basil Termini；代码贡献：Carsten Teibes。游戏代码采用 CC0；libtonc（J Vijn，MIT，https://github.com/gbadev-org/libtonc）、maxmod（Mukunda Johnson，ISC，https://github.com/devkitPro/maxmod）各自保留许可。devkitARM 启动代码采用 MPL 2.0，随包提供公开的 gba_crt0.s 源码和原始来源 https://github.com/devkitPro/devkitarm-crtls；作者发行 ROM 未附编译工具链清单，所附源文件为公开参考快照，不宣称是该 ROM 的精确构建输入。\n"
            credits += f"\n## 封面美术\n\n原作美术：{artwork['author']}。许可：{artwork['license']}。\n\n素材来自原作源码仓库 {artwork['source_repository']}；精确路径、原始 SHA-256、冻结源码压缩包摘要及导出图片摘要见 artwork/provenance.json，原件保留在 artwork/source/。\n\nContinue 负责 SVG 排版、比例适配、像素素材放大与分色，以及新增的背景图形；这些修改按 {artwork['license']} 发布。不使用实体发行盒绘，不暗示原作者合作或背书。\n"
            if game["platform"] == "nes":
                credits += "\n使用 1.1 标签中的 Sinbad 图块制作离线双人封面；不使用新版角色或联机宣传。\n"
            (source / "CREDITS.md").write_text(credits)
            notes = f"# {args.version}\n\n- 用已获许可的原作美术和 SVG 排版替换临时黑底小截图封面。\n- 同步游戏库竖版封面、Cart 横版封面与图标，补齐逐素材来源、原始摘要和改编声明。\n- 升级时仅替换同一 Cart 的旧临时封面；保留玩家自己选择的封面和已编辑资料。\n- 游戏 ROM 与已有截图不变。\n\n# 1.0.0\n\n- 首次发布随附游戏、资料、截图、署名与许可。\n"
            (source / "RELEASE_NOTES.md").write_text(notes)
            (resource / "continue.toml").write_text(f'''schema = "continue.resource.v1"
    type = "content"
    id = "org.continue.resource.game.{slug}"
    name = {text(title)}
    version = {text(game['version'])}
    author = {text(game['author'])}
    license = {text(game['license'])}
    description = {text(game['summary'])}
    entrypoint = {text(game['rom'])}
    [content]
    platform = {text(game['platform'])}
    metadata_pack = "metadata.json"
    ''')
            fields = dict(summary=game["summary"], developer=game["author"], genre=game["genre"], players=game["players"])
            if game["year"]: fields["year"] = game["year"]
            images=[]
            for name,purpose in [("box-art.png","cover")]+[(f"screenshot-{i}.png","screenshot") for i in range(1,4)]:
                data=(media/name).read_bytes()
                image = dict(path="media/"+name, sha256=digest(data), purpose=purpose, source_url=artwork["source_repository"] if purpose=="cover" else game["homepage"], caption=title)
                if purpose == "cover": image["replaces_sha256"] = artwork["replaces_cover_sha256"]
                images.append(image)
            pack=dict(schema="continue.game-data.v1", games=[dict(sha256=digest(rom), platform=game["platform"], title=title, rom=game["rom"], fields=fields, media=images)])
            (resource / "metadata.json").write_bytes(encoded(pack))
            provenance=dict(schema="continue.community-game-input.v1",game=title,rom_sha256=digest(rom),rom_byte_size=len(rom),homepage=game["homepage"],source_repository="https://github.com/"+game["repo"],source_archive_sha256=digest((upstream/({'tobu':'tobu.tar.gz','tilt':'tilt-1.1.tar.gz','miniplanets':'miniplanets.tar.gz','2048':'2048.tar.gz'}[game['capture']])).read_bytes()),source_tag="1.1" if game["platform"]=="nes" else None,rom_modified=False,screenshots="Continue Dash / macOS arm64 / software libretro",credits="CREDITS.md")
            provenance["artwork"] = artwork
            (source/"PROVENANCE.json").write_bytes(encoded(provenance))
            include=["game/","README.md","CREDITS.md","RELEASE_NOTES.md","PROVENANCE.json","LICENSES/","artwork/"]
            if game["platform"]=="gba": include.append("third-party-source/")
            (source / "cartfile.toml").write_text(f'''schema = "continue.cartfile.v2"
    id = {text(cart_id)}
    name = {{ "zh-CN" = {text(title)}, en = {text(title)} }}
    summary = {{ "zh-CN" = {text(game['summary'])}, en = {text(game['english'])} }}
    default_locale = "zh-CN"
    tags = ["homebrew", "game", "{game['platform']}", "{'multiplayer' if game['platform']=='nes' else 'single-player'}"]
    version = {text(args.version)}
    author = {text(game['author'])}
    publisher = "Continue"
    description = {text(game['summary'])}
    [presentation]
    icon = "game/media/icon.png"
    cover = "game/media/cover.png"
    screenshots = ["game/media/screenshot-1.png", "game/media/screenshot-2.png", "game/media/screenshot-3.png"]
    [links]
    homepage = {text(game['homepage'])}
    source = "https://github.com/{game['repo']}"
    [artifact]
    format = "cart.zip.v1"
    [artifact.target]
    [include]
    paths = {json.dumps(include)}
    ''')
        destination=ROOT / "crates/continue-application/assets/bundled-game-carts" / f"{slug}-{args.version}.cart"
        candidate=args.work / f"{slug}-{args.version}.cart"
        destination.parent.mkdir(parents=True,exist_ok=True)
        if args.registry_only:
            candidate=destination
            result=subprocess.run([str(cli),"verify",str(candidate)],check=True,capture_output=True,text=True)
        else:
            for command in [["inspect",str(source)],["pack",str(source),"--out",str(candidate)],["verify",str(candidate)]]:
                result=subprocess.run([str(cli),*command],check=True,capture_output=True,text=True)
        report=json.loads(result.stdout)
        body=candidate.read_bytes(); immutable(destination,body)
        artifact_path=f"artifacts/{slug}-{args.version}.{digest(body)}.cart"
        immutable(args.registry/artifact_path,body)
        pin=dict(cart_id=cart_id,version=args.version,bundle_sha256=digest(body),bundle_byte_size=len(body),bundle_url=destination.relative_to(ROOT).as_posix(),download_url=base+artifact_path,kind="content",rom_sha256=digest(rom),upstream=game["homepage"])
        pins.append(pin)
        rust+=f'    ("{cart_id}", include_bytes!("../assets/bundled-game-carts/{destination.name}")),\n'
        def document(name):
            data=(source/name).read_bytes();path=f"registry-documents/{digest(data)}.md";immutable(args.registry/path,data)
            return dict(url=path,sha256="sha256:"+digest(data),byte_size=len(data),base_url=base)
        media_refs={}
        for role,names in dict(icon=["icon.png"],cover=["cover.png"],screenshots=[f"screenshot-{i}.png" for i in range(1,4)]).items():
            refs=[]
            for name in names:
                im=Image.open(media/name)
                output=io.BytesIO();im.save(output,format="WEBP",lossless=True)
                data=output.getvalue();path=f"media/{digest(data)}.webp";immutable(args.registry/path,data)
                refs.append(dict(url=path,sha256="sha256:"+digest(data),byte_size=len(data),width=im.width,height=im.height))
            media_refs[role]=[[item] for item in refs] if role=="screenshots" else refs
        manifest=__import__('tomllib').loads((source/'cartfile.toml').read_text())
        common=dict(cart_id=cart_id,name=manifest['name'],summary=manifest['summary'],default_locale='zh-CN',tags=manifest['tags'],publisher=manifest['publisher'],resource_types=['content'],updated_at='2026-12-03T00:00:00Z',media=media_refs)
        artifact=dict(cart_artifact='artifact.'+digest(body),artifact_target={},format='cart.zip.v1',bundle_sha256='sha256:'+digest(body),byte_size=len(body),download=dict(kind='http',url=base+artifact_path),resources=report['resources'],author=game['author'],signature=dict(status='not_provided'))
        detail=dict(**common,schema='continue.cart-detail.v2',description=manifest['description'],repository=dict(url='https://github.com/continue-works/arcade-community-carts'),readme=document('README.md'),releases=[dict(cart_release=args.version,prerelease=False,published_at='2026-12-03T00:00:00Z',updated_at='2026-12-03T00:00:00Z',readme=document('README.md'),release_notes=document('RELEASE_NOTES.md'),artifacts=[artifact])])
        detail["releases"] += [release for release in previous_details.get(cart_id, {}).get("releases", []) if release["cart_release"] != args.version]
        data=encoded(detail);path=f'carts/{cart_id}.{digest(data)}.json';immutable(args.registry/path,data)
        listing.append(dict(**common,latest_version=args.version,prerelease=False,published_at='2026-12-03T00:00:00Z',detail=dict(url=path,sha256='sha256:'+digest(data),byte_size=len(data))))
        print(slug,len(body),digest(body))
    (ROOT/'config/bundled-game-carts.json').write_bytes(encoded(dict(schema='continue.bundled-game-carts.v1',carts=pins)))
    (ROOT/'crates/continue-application/src/bundled_game_assets.rs').write_text(rust+'];\n')
    registry=dict(schema='continue.cart-registry.v2',id='org.continue.community',name='Continue 社区精选',description='Continue 整理的社区自制游戏。原作者与许可随包保留；内置来源不代表作者合作或签名验证。',carts=listing,withdrawn_artifacts=[],curation=dict(featured=[x['cart_id'] for x in listing],order=[x['cart_id'] for x in listing]))
    registry['revision']=digest(encoded(registry));(args.registry/'registry.json').write_bytes(encoded(registry))


if __name__ == '__main__':
    main()
