import os
def w(p, s):
    p = 'app-src/' + p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s.strip() + '\n')

w('settings.gradle', '''
pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { google(); mavenCentral() } }
include ':app'
''')
w('gradle.properties', 'org.gradle.jvmargs=-Xmx2g')
w('build.gradle', '''
plugins {
  id 'com.android.application' version '8.5.2' apply false
  id 'org.jetbrains.kotlin.android' version '1.9.24' apply false
}
''')
w('app/build.gradle', '''
plugins { id 'com.android.application'; id 'org.jetbrains.kotlin.android' }
android {
  namespace 'com.akhil.ashboard'
  compileSdk 34
  defaultConfig {
    applicationId 'com.akhil.ashboard'
    minSdk 26
    targetSdk 34
    versionCode((System.getenv('GITHUB_RUN_NUMBER') ?: '1') as int)
    versionName '1.0'
  }
  signingConfigs { debug {
    storeFile file('../../signing.jks'); storePassword 'ashboard'; keyAlias 'ash'; keyPassword 'ashboard'
  } }
  compileOptions { sourceCompatibility JavaVersion.VERSION_17; targetCompatibility JavaVersion.VERSION_17 }
  kotlinOptions { jvmTarget = '17' }
}
''')
w('app/src/main/AndroidManifest.xml', '''
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
  <application android:label="Ashboard" android:icon="@drawable/ic">
    <activity android:name=".Setup" android:exported="true" android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
      <intent-filter>
        <action android:name="android.intent.action.MAIN"/>
        <category android:name="android.intent.category.LAUNCHER"/>
      </intent-filter>
    </activity>
    <service android:name=".Ime" android:exported="true" android:permission="android.permission.BIND_INPUT_METHOD">
      <intent-filter><action android:name="android.view.InputMethod"/></intent-filter>
      <meta-data android:name="android.view.im" android:resource="@xml/method"/>
    </service>
  </application>
</manifest>
''')
w('app/src/main/res/xml/method.xml', '<input-method xmlns:android="http://schemas.android.com/apk/res/android" android:settingsActivity="com.akhil.ashboard.Setup"/>')
w('app/src/main/res/drawable/ic.xml', '''
<vector xmlns:android="http://schemas.android.com/apk/res/android" xmlns:aapt="http://schemas.android.com/aapt" android:width="48dp" android:height="48dp" android:viewportWidth="48" android:viewportHeight="48">
  <path android:pathData="M14,0H34Q48,0 48,14V34Q48,48 34,48H14Q0,48 0,34V14Q0,0 14,0Z">
    <aapt:attr name="android:fillColor"><gradient android:startX="0" android:startY="0" android:endX="48" android:endY="48" android:startColor="#8B7BFF" android:endColor="#FF6FA8"/></aapt:attr>
  </path>
  <path android:fillColor="#40FFFFFF" android:strokeColor="#90FFFFFF" android:strokeWidth="1" android:pathData="M16,8H32Q40,8 40,16V32Q40,40 32,40H16Q8,40 8,32V16Q8,8 16,8Z"/>
  <path android:strokeColor="#FFFFFF" android:strokeWidth="3.5" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M15,33L24,15L33,33M20,28Q24,31 28,28"/>
</vector>
''')

J = 'app/src/main/java/com/akhil/ashboard/'
w(J+'Setup.kt', r'''
package com.akhil.ashboard
import android.app.Activity
import android.content.Intent
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.provider.Settings
import android.view.inputmethod.InputMethodManager
import android.widget.*
import java.io.File

class Setup : Activity() {
  private fun card() = GradientDrawable(GradientDrawable.Orientation.TL_BR, intArrayOf(0x40ffffff, 0x14ffffff)).apply { cornerRadius = 60f; setStroke(2, 0x55ffffff) }
  override fun onCreate(b: Bundle?) {
    super.onCreate(b)
    val p = getSharedPreferences("ash", MODE_PRIVATE)
    val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(56, 140, 56, 56) }
    fun add(v: android.view.View) {
      box.addView(v, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = 28 })
      v.alpha = 0f; v.translationY = 60f
      v.animate().alpha(1f).translationY(0f).setStartDelay(box.childCount * 60L).setDuration(420).start()
    }
    fun label(t: String, size: Float) = add(TextView(this).apply { text = t; textSize = size; setTextColor(-1) })
    fun button(t: String, f: (Button) -> Unit) = add(Button(this).also { v ->
      v.text = t; v.isAllCaps = false; v.textSize = 16f; v.setTextColor(-1); v.background = card(); v.stateListAnimator = null
      v.setPadding(40, 44, 40, 44)
      v.setOnClickListener { v.animate().scaleX(.95f).scaleY(.95f).setDuration(80).withEndAction { v.animate().scaleX(1f).scaleY(1f).start(); f(v) }.start() }
    })
    label("Ashboard", 40f)
    label("Soft glass. Smooth typing.", 15f)
    button("1  Enable Ashboard") { startActivity(Intent(Settings.ACTION_INPUT_METHOD_SETTINGS)) }
    button("2  Switch keyboard") { getSystemService(InputMethodManager::class.java).showInputMethodPicker() }
    label("Languages", 20f)
    button("Choose languages") {
      val all = assets.open("langs.txt").bufferedReader().readLines().map { it.split("|") }
      val on = p.getStringSet("langs", setOf("en", "hi", "bn", "as"))!!.toMutableSet()
      android.app.AlertDialog.Builder(this).setTitle("Languages")
        .setMultiChoiceItems(all.map { it[1] }.toTypedArray(), BooleanArray(all.size) { all[it][0] in on }) { _, i, c -> if (c) on.add(all[i][0]) else on.remove(all[i][0]) }
        .setPositiveButton("Save") { _, _ -> p.edit().putStringSet("langs", on).apply() }.show()
    }
    fun choice(key: String, title: String, names: List<String>, values: List<Int>, def: Int) {
      fun text() = title + "  •  " + names[values.indexOf(p.getInt(key, def)).coerceAtLeast(0)]
      button(text()) { p.edit().putInt(key, values[(values.indexOf(p.getInt(key, def)) + 1) % values.size]).apply(); it.text = text() }
    }
    label("Look and feel", 20f)
    choice("theme", "Theme", listOf("Iris", "Lagoon", "Peach", "Midnight", "Cloud"), listOf(0, 1, 2, 3, 4), 0)
    choice("effect", "Touch effect", listOf("None", "Ripple", "Sparkle"), listOf(0, 1, 2), 1)
    choice("height", "Keyboard height", listOf("Short", "Normal", "Tall", "Extra tall"), listOf(88, 100, 110, 118), 100)
    choice("radius", "Key shape", listOf("Square", "Soft", "Round"), listOf(5, 13, 23), 13)
    choice("hold", "Long press", listOf("Fast", "Normal", "Slow"), listOf(220, 350, 550), 350)
    button("Choose photo background") { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE), 1) }
    button("Remove photo") { File(filesDir, "bg.jpg").delete(); Toast.makeText(this, "Removed", Toast.LENGTH_SHORT).show() }
    fun toggle(key: String, name: String, def: Boolean) {
      fun text() = name + if (p.getBoolean(key, def)) "  •  On" else "  •  Off"
      button(text()) { p.edit().putBoolean(key, !p.getBoolean(key, def)).apply(); it.text = text() }
    }
    label("Typing", 20f)
    toggle("numrow", "Number row", false)
    toggle("popup", "Key pop-up", true)
    toggle("swipe", "Swipe typing", true)
    toggle("suggest", "Suggestions", true)
    toggle("caps", "Auto-capitalise", true)
    toggle("period", "Double space for full stop", true)
    toggle("vibe", "Vibration", true)
    toggle("sound", "Key sound", false)
    toggle("auto", "Autocorrect", true)
    add(EditText(this).apply { hint = "Type here to test"; setTextColor(-1); setHintTextColor(0x99ffffff.toInt()); background = card(); setPadding(44, 40, 44, 40) })
    setContentView(ScrollView(this).apply {
      background = GradientDrawable(GradientDrawable.Orientation.TL_BR, intArrayOf(0xff2a2158.toInt(), 0xff0d0e1c.toInt(), 0xff3b1f3d.toInt()))
      isFillViewport = true; addView(box)
    })
  }
  override fun onActivityResult(req: Int, res: Int, data: Intent?) {
    val uri = data?.data ?: return
    contentResolver.openInputStream(uri)?.use { input -> File(filesDir, "bg.jpg").outputStream().use { input.copyTo(it) } }
    Toast.makeText(this, "Background saved", Toast.LENGTH_SHORT).show()
  }
}
''')

w(J+'Ime.kt', r'''
package com.akhil.ashboard
import android.content.ClipboardManager
import android.inputmethodservice.InputMethodService
import android.view.KeyEvent
import android.view.View
import android.view.inputmethod.EditorInfo

class Ime : InputMethodService() {
  private var board: Board? = null
  private var undo: Pair<String, String>? = null
  override fun onCreateInputView(): View { return Board(this).also { board = it } }
  override fun onStartInputView(info: EditorInfo?, restarting: Boolean) {
    super.onStartInputView(info, restarting)
    val number = (info?.inputType ?: 0) and 15 in 2..4
    undo = null
    board?.start(if (number) 1 else 0)
    caps()
  }
  override fun onUpdateSelection(a: Int, b: Int, c: Int, d: Int, e: Int, f: Int) {
    super.onUpdateSelection(a, b, c, d, e, f); caps()
    board?.suggest(if (on("suggest") && smart() && word().isNotEmpty()) Words.suggest(word()) else emptyList())
  }
  private fun caps() {
    val type = currentInputEditorInfo?.inputType ?: return
    board?.autoShift(on("caps") && (currentInputConnection?.getCursorCapsMode(type) ?: 0) != 0)
  }
  private fun smart(): Boolean {
    val t = currentInputEditorInfo?.inputType ?: return false
    return t and 15 == 1 && t and 0xff0 !in listOf(0x10, 0x20, 0x80, 0x90, 0xd0, 0xe0)
  }
  private fun before(n: Int) = currentInputConnection?.getTextBeforeCursor(n, 0)?.toString() ?: ""
  private fun word() = before(32).takeLastWhile { it.isLetter() || Character.getType(it).toByte() in listOf(Character.NON_SPACING_MARK, Character.COMBINING_SPACING_MARK) }
  private fun on(k: String) = getSharedPreferences("ash", MODE_PRIVATE).getBoolean(k, true)
  fun type(s: String) {
    undo = null
    val w = word()
    if (s in listOf(" ", ".", ",") && w.isNotEmpty() && smart() && getSharedPreferences("ash", MODE_PRIVATE).getBoolean("auto", true)) {
      Words.fix(w)?.let { currentInputConnection?.deleteSurroundingText(w.length, 0); currentInputConnection?.commitText(it + s, 1); undo = w to it + s; return }
    }
    val two = before(2)
    if (s == " " && on("period") && smart() && two.length == 2 && two[0].isLetter() && two[1] == ' ') {
      currentInputConnection?.deleteSurroundingText(1, 0); currentInputConnection?.commitText(". ", 1); return
    }
    currentInputConnection?.commitText(s, 1)
  }
  fun edit(a: String) {
    val menu = mapOf("Select all" to android.R.id.selectAll, "Copy" to android.R.id.copy, "Cut" to android.R.id.cut, "Paste" to android.R.id.paste)
    val move = mapOf("←" to 21, "→" to 22, "↑" to 19, "↓" to 20, "Home" to 122, "End" to 123)
    menu[a]?.let { currentInputConnection?.performContextMenuAction(it) }
    move[a]?.let { press(it) }
  }
  fun pick(s: String) {
    currentInputConnection?.deleteSurroundingText(word().length, 0)
    currentInputConnection?.commitText("$s ", 1); undo = null
  }
  fun swiped(s: String, upper: Boolean) {
    val gap = if (before(1).isNotEmpty() && !before(1).last().isWhitespace()) " " else ""
    currentInputConnection?.commitText(gap + if (upper) s.replaceFirstChar { it.uppercase() } else s, 1); undo = null
  }
  fun press(code: Int) = sendDownUpKeyEvents(code)
  fun delete() {
    val u = undo; undo = null
    if (u != null && before(u.second.length) == u.second) {
      currentInputConnection?.deleteSurroundingText(u.second.length, 0); currentInputConnection?.commitText(u.first, 1)
    } else press(KeyEvent.KEYCODE_DEL)
  }
  fun enter() {
    val o = currentInputEditorInfo?.imeOptions ?: 0
    val action = o and EditorInfo.IME_MASK_ACTION
    if (o and EditorInfo.IME_FLAG_NO_ENTER_ACTION == 0 && action > EditorInfo.IME_ACTION_NONE)
      currentInputConnection?.performEditorAction(action)
    else sendKeyChar('\n')
  }
  private val saver = ClipboardManager.OnPrimaryClipChangedListener {
    val clip = getSystemService(ClipboardManager::class.java).primaryClip
    val secret = clip?.description?.extras?.getBoolean("android.content.extra.IS_SENSITIVE") == true
    val t = if (clip != null && clip.itemCount > 0) clip.getItemAt(0).text?.toString()?.take(2000) else null
    if (!secret && !t.isNullOrBlank()) {
      val p = getSharedPreferences("ash", MODE_PRIVATE)
      val old = p.getString("clips", "")!!.split('\u0001').filter { it.isNotEmpty() && it != t }
      p.edit().putString("clips", (listOf(t) + old).take(6).joinToString("\u0001")).apply()
    }
  }
  override fun onCreate() { super.onCreate(); getSystemService(ClipboardManager::class.java).addPrimaryClipChangedListener(saver) }
  override fun onDestroy() { getSystemService(ClipboardManager::class.java).removePrimaryClipChangedListener(saver); super.onDestroy() }
  fun voice() {
    val imm = getSystemService(android.view.inputmethod.InputMethodManager::class.java)
    val v = imm.enabledInputMethodList.firstOrNull { m -> (0 until m.subtypeCount).any { m.getSubtypeAt(it).mode == "voice" } }
    if (v != null && android.os.Build.VERSION.SDK_INT >= 28) switchInputMethod(v.id)
    else android.widget.Toast.makeText(this, "Enable Google voice typing first", android.widget.Toast.LENGTH_SHORT).show()
  }
  fun hide() = requestHideSelf(0)
}
''')
w(J+'Board.kt', r'''
package com.akhil.ashboard
import android.content.Context
import android.content.Intent
import android.graphics.*
import android.media.AudioManager
import android.view.*
import android.view.animation.OvershootInterpolator
import java.io.File
import kotlin.math.cos
import kotlin.math.sin
import android.view.inputmethod.InputMethodManager
import kotlin.math.abs

class Theme(val top: String, val bottom: String, val blob: String, val text: String, val accent: String)
class Key(val code: String, val r: RectF, val hint: String = "")

class Board(private val ime: Ime) : View(ime) {
  private val themes = listOf(
    Theme("#1b1d3a", "#0d0e1c", "#ff6fa8", "#ffffff", "#8b7bff"),
    Theme("#0f2f3a", "#0a1420", "#3ad6c5", "#f2fffd", "#14b8a6"),
    Theme("#3b1f3d", "#170d1e", "#ff9a6b", "#fff6f2", "#f4657a"),
    Theme("#101012", "#000000", "#4a5568", "#ffffff", "#3b82f6"),
    Theme("#eef1fb", "#dde6f6", "#c7b8ff", "#1c1d24", "#6d5dfc"))
  private val prefs = ime.getSharedPreferences("ash", Context.MODE_PRIVATE)
  private var theme = prefs.getInt("theme", 0)
  private var d = resources.displayMetrics.density
  private val p = Paint(Paint.ANTI_ALIAS_FLAG)
  private val keys = mutableListOf<Key>()
  private var mode = 0 // 0 letters, 1 symbols, 2 more symbols, 3 emoji
  private var shift = 0 // 0 off, 1 once, 2 locked
  private var down: Key? = null
  private var pointer = -1
  private var startX = 0f
  private var startY = 0f
  private var lastX = 0f
  private var lastY = 0f
  private var used = false
  private var scroll = 0f
  private var tab = 1
  private var lastShift = 0L
  private val langs = ime.assets.open("langs.txt").bufferedReader().readLines().map { it.split("|") }
  private val fx = mutableListOf<Triple<Float, Float, Long>>()
  private val lang get() = langs.firstOrNull { it[0] == prefs.getString("lang", "en") } ?: langs[0]
  private val extra get() = if (prefs.getBoolean("numrow", false)) 54 * d else 0f
  private fun gridEnd() = 210 * d + extra
  private fun nextLang() {
    val on = prefs.getStringSet("langs", setOf("en", "hi", "bn", "as"))!!
    val list = langs.map { it[0] }.filter { it in on }.ifEmpty { listOf("en") }
    prefs.edit().putString("lang", list[(list.indexOf(lang[0]) + 1) % list.size]).apply()
    shift = 0; Words.load(ime, lang[0]); anim = now(); layoutKeys()
  }
  private var sugs = listOf<String>()
  private var swiping = false
  private var trail = ""
  private val line = Path()
  fun suggest(s: List<String>) { if (s != sugs) { sugs = s; layoutKeys() } }
  private val tabs = listOf("Recent", "Faces", "Hands", "Love", "Nature", "Food", "Fun")
  private val emoji = listOf(
    "😀 😃 😄 😁 😆 😅 🤣 😂 🙂 🙃 😉 😊 😇 🥰 😍 🤩 😘 😋 😛 😜 🤪 🤗 🤭 🤫 🤔 🤐 😐 😑 😶 😏 😒 🙄 😬 😌 😔 😪 😴 😷 🤒 🤢 🤮 🥵 🥶 😵 🤯 🥳 😎 🤓 😕 😟 🙁 😮 😲 😳 🥺 😨 😰 😢 😭 😱 😖 😞 😓 😩 😫 🥱 😤 😡 😠 🤬 😈 💀 💩 🤡 👻 👽 🤖",
    "👋 🤚 ✋ 🖖 👌 🤌 🤏 ✌️ 🤞 🤟 🤘 🤙 👈 👉 👆 👇 ☝️ 👍 👎 ✊ 👊 🤛 🤜 👏 🙌 👐 🤲 🤝 🙏 ✍️ 💅 🤳 💪 👀 🧠",
    "❤️ 🧡 💛 💚 💙 💜 🖤 🤍 🤎 💔 ❣️ 💕 💞 💓 💗 💖 💘 💝 💟 💋 💯 💢 💥 💫 💦 💨",
    "🐶 🐱 🐭 🐹 🐰 🦊 🐻 🐼 🐨 🐯 🦁 🐮 🐷 🐸 🐵 🐔 🐧 🐦 🦆 🦅 🦉 🐺 🐴 🦄 🐝 🦋 🐢 🐍 🐙 🐠 🐬 🐳 🌵 🎄 🌲 🌴 🌱 🍀 🌸 🌹 🌻 🌞 🌙 ⭐ 🔥 🌈 ⛄",
    "🍎 🍊 🍋 🍌 🍉 🍇 🍓 🍒 🍑 🥭 🍍 🥥 🥑 🍅 🌽 🥕 🍞 🧀 🍗 🍔 🍟 🍕 🌭 🌮 🌯 🍜 🍝 🍣 🍛 🍚 🍦 🍩 🍪 🎂 🍰 🍫 🍬 ☕ 🍵 🥤",
    "⚽ 🏀 🏈 ⚾ 🎾 🏐 🏓 🏸 🏏 🎮 🎲 🎯 🎨 🎬 🎤 🎧 🎸 🎹 🏆 🥇 🎉 🎊 🎁 🎈 🚗 🚕 🚲 ✈️ 🚀 🏠 📱 💻 📷 💡 💰 📚 ✅ ❌ ❓ ❗")
    .map { it.split(" ") }

  private fun clips() = prefs.getString("clips", "")!!.split('\u0001').filter { it.isNotEmpty() }
  fun start(m: Int) {
    val file = File(ime.filesDir, "bg.jpg")
    photo = if (file.exists()) BitmapFactory.decodeFile(file.path, BitmapFactory.Options().apply { inSampleSize = 2 }) else null
    d = resources.displayMetrics.density * prefs.getInt("height", 100) / 100f
    Words.load(ime, lang[0]); requestLayout()
    anim = now(); mode = m; theme = prefs.getInt("theme", 0); layoutKeys() }
  fun autoShift(on: Boolean) { if (lang.size < 8 && shift != 2) { shift = if (on) 1 else 0; invalidate() } }

  override fun onMeasure(w: Int, h: Int) = setMeasuredDimension(MeasureSpec.getSize(w), (272 * d + extra).toInt())
  override fun onSizeChanged(w: Int, h: Int, ow: Int, oh: Int) = layoutKeys()

  private fun row(y: Float, items: List<String>, weights: List<Float>, inset: Float = 0f, hints: String = "") {
    val unit = (width - 6 * d - 2 * inset) / weights.sum()
    var x = 3 * d + inset
    items.forEachIndexed { i, c ->
      val cw = unit * weights[i]
      keys.add(Key(c, RectF(x + 2.5f * d, y + 4 * d, x + cw - 2.5f * d, y + 50 * d), hints.getOrNull(i)?.toString() ?: ""))
      x += cw
    }
  }
  private fun chars(y: Float, s: String, hints: String = "", inset: Float = 0f) =
    row(y, s.map { it.toString() }, List(s.length) { 1f }, inset, hints)

  private fun layoutKeys() {
    if (width == 0) return
    keys.clear()
    val h = 54 * d; val y = 48 * d + extra
    val bar = if (mode == 3) tabs.map { "tab:$it" } else if (mode == 0 && sugs.isNotEmpty()) sugs.map { "sug:$it" } else listOf("emoji", "clip", "edit", "mic", "theme", "settings", "hide")
    val bw = width.toFloat() / bar.size
    bar.forEachIndexed { i, c -> keys.add(Key(c, RectF(i * bw, 0f, (i + 1) * bw, 46 * d))) }
    if (extra > 0 && mode < 3) chars(48 * d, "1234567890")
    if (mode == 5) {
      listOf("Select all", "Copy", "Cut", "Paste", "Home", "↑", "End", "←", "↓", "→").forEachIndexed { i, n ->
        val col = if (i < 4) i else (i - 4) % 3
        val cw = width / (if (i < 4) 4f else 3f)
        val top = y + (if (i < 4) 0 else 1 + (i - 4) / 3) * h
        keys.add(Key("e:$n", RectF(col * cw + 4 * d, top + 4 * d, (col + 1) * cw - 4 * d, top + 50 * d)))
      }
      row(y + 3 * h, listOf("abc", " ", "del"), listOf(2f, 6f, 2f))
    } else if (mode == 4) {
      clips().take(6).forEachIndexed { i, _ ->
        val x = (i % 2) * width / 2f; val top = y + (i / 2) * h
        keys.add(Key("clip:$i", RectF(x + 5 * d, top + 4 * d, x + width / 2f - 5 * d, top + 50 * d)))
      }
      row(y + 3 * h, listOf("abc", "clear", "del"), listOf(2f, 6f, 2f))
    } else if (mode == 3) {
      row(y + 3 * h, listOf("abc", " ", "del"), listOf(2f, 6f, 2f))
    } else {
      if (mode == 0) {
        val l = lang
        val o = if (shift > 0 && l.size >= 8) 5 else 2
        val r1 = l.getOrElse(o) { l[2] }
        val r2 = l.getOrElse(o + 1) { l[3] }
        chars(y, r1, if (extra == 0f && r1.first() < 'z') "1234567890" else "")
        chars(y + h, r2, if (r2.first() < 'z') "@#$&*-+()" else "", if (r2.length < r1.length) width * .04f else 0f)
      } else {
        chars(y, if (mode == 1) "1234567890" else "~`|•√π÷×¶∆")
        chars(y + h, if (mode == 1) "@#₹_&-+()/" else "£€$¢^°={}\\")
      }
      val third = when (mode) { 0 -> lang.getOrElse(if (shift > 0 && lang.size >= 8) 7 else 4) { lang[4] }; 1 -> "*\"':;!?"; else -> "%©®™✓[]" }
      val first = when (mode) { 0 -> "shift"; 1 -> "more"; else -> "sym" }
      row(y + 2 * h, listOf(first) + third.map { it.toString() } + "del", listOf(1.5f) + List(third.length) { 1f } + 1.5f)
      row(y + 3 * h, listOf(if (mode == 0) "sym" else "abc", ",", "emoji", "globe", " ", ".", "enter"), listOf(1.5f, 1f, 1f, 1f, 3.5f, 1f, 1.5f))
    }
    invalidate()
  }

  private fun list(): List<String> =
    if (tab == 0) prefs.getString("recent", "")!!.split(" ").filter { it.isNotEmpty() } else emoji[tab - 1]

  private var anim = 0L
  private var flash = 0L
  private val lifted = HashMap<String, Long>()
  private var photo: Bitmap? = null
  private fun now() = android.os.SystemClock.uptimeMillis()
  private fun ease(t: Long, ms: Float): Float { val x = 1f - ((now() - t) / ms).coerceIn(0f, 1f); return 1f - x * x * x }

  private fun glass(c: Canvas, r: RectF, on: Boolean, t: Theme, radius: Float) {
    val light = Color.luminance(Color.parseColor(t.top)) > .5f
    c.save(); c.translate(r.left, r.top)
    val b = RectF(0f, 0f, r.width(), r.height())
    p.style = Paint.Style.FILL; p.color = Color.WHITE
    p.shader = LinearGradient(0f, 0f, 0f, b.height(), if (light) 0xe6ffffff.toInt() else 0x38ffffff, if (light) 0x99ffffff.toInt() else 0x12ffffff, Shader.TileMode.CLAMP)
    if (on) { p.shader = null; p.color = Color.parseColor(t.accent) }
    c.drawRoundRect(b, radius, radius, p)
    p.style = Paint.Style.STROKE; p.strokeWidth = d; p.color = Color.WHITE
    p.shader = LinearGradient(0f, 0f, b.width() * .4f, b.height(), 0x90ffffff.toInt(), 0x0cffffff, Shader.TileMode.CLAMP)
    c.drawRoundRect(b, radius, radius, p)
    p.shader = null; p.style = Paint.Style.FILL; c.restore()
  }

  override fun onDraw(c: Canvas) {
    val t = themes[theme]
    val text = Color.parseColor(t.text); val accent = Color.parseColor(t.accent)
    val w = width.toFloat(); val h = height.toFloat()
    p.style = Paint.Style.FILL; p.color = Color.WHITE
    p.shader = LinearGradient(0f, 0f, w, h, Color.parseColor(t.top), Color.parseColor(t.bottom), Shader.TileMode.CLAMP)
    c.drawRect(0f, 0f, w, h, p)
    val img = photo
    if (img != null) {
      val k = maxOf(w / img.width, h / img.height)
      p.shader = null; p.alpha = (255 * ease(anim, 400f)).toInt()
      c.drawBitmap(img, null, RectF((w - img.width * k) / 2, (h - img.height * k) / 2, (w + img.width * k) / 2, (h + img.height * k) / 2), p)
      c.drawColor(0x66000000)
    } else {
      val time = now() / 2600.0
      listOf(t.blob, t.accent, t.blob).forEachIndexed { i, col ->
        val x = w * (.15f + .35f * i) + (sin(time + i * 2) * w * .12).toFloat()
        val y = h * .5f + (cos(time * .8 + i * 3) * h * .35).toFloat()
        val rgb = Color.parseColor(col) and 0xffffff
        c.save(); c.translate(x, y)
        p.shader = RadialGradient(0f, 0f, w * .36f, rgb or 0x70000000, rgb, Shader.TileMode.CLAMP)
        c.drawCircle(0f, 0f, w * .36f, p); c.restore()
      }
    }
    p.shader = null; p.alpha = 255; p.textAlign = Paint.Align.CENTER
    val e = ease(anim, 260f)
    c.saveLayerAlpha(0f, 0f, w, h, (255 * e).toInt())
    c.translate(0f, (1 - e) * 18 * d)
    if (mode == 3) {
      val cell = w / 8f
      c.save(); c.clipRect(0f, 48 * d, w, gridEnd())
      p.textSize = 27 * d; p.color = text
      list().forEachIndexed { i, em -> c.drawText(em, (i % 8 + .5f) * cell, 48 * d + (i / 8) * cell - scroll + cell * .7f, p) }
      c.restore()
    }
    if (mode == 4 && clips().isEmpty()) { p.color = text; p.textSize = 14 * d; c.drawText("Copy something and it appears here", w / 2, 128 * d, p) }
    for (k in keys) {
      val r = k.r
      val toolbar = r.top == 0f
      val press = if (k === down) .91f else lifted[k.code]?.let { .91f + .09f * OvershootInterpolator(3f).getInterpolation(((now() - it) / 220f).coerceIn(0f, 1f)) } ?: 1f
      c.save(); c.scale(press, press, r.centerX(), r.centerY())
      if (!toolbar) glass(c, r, k === down || k.code == "enter" || (k.code == "shift" && shift > 0), t, prefs.getInt("radius", 13) * d)
      else if (k === down) glass(c, RectF(r.centerX() - 22 * d, 5 * d, r.centerX() + 22 * d, 43 * d), false, t, 19 * d)
      var label = when {
        k.code.startsWith("tab:") || k.code.startsWith("sug:") -> k.code.drop(4)
        k.code.startsWith("clip:") -> clips().getOrNull(k.code.drop(5).toInt())?.replace('\n', ' ') ?: ""
        k.code == "sym" -> "?123"
        k.code == "abc" -> "ABC"
        k.code == "more" -> "=\\<"
        k.code == " " -> lang[1]
        k.code.startsWith("e:") -> k.code.drop(2)
        k.code == "clear" -> "Clear all"
        k.code.length == 1 -> if (mode == 0 && shift > 0) k.code.uppercase() else k.code
        else -> null
      }
      if (label != null) {
        p.color = if (toolbar && tabs.indexOf(label) == tab) accent else text
        p.textSize = (if (toolbar || k.code.startsWith("clip:")) 13 else if (label.length > 1) 14 else 23) * d
        val fit = p.breakText(label, true, r.width() - 10 * d, null)
        if (fit < label.length) label = label.take(maxOf(0, fit - 1)) + "…"
        if (k.code == " ") p.alpha = 120
        c.drawText(label, r.centerX(), r.centerY() + p.textSize * .35f, p)
        if (k.hint.isNotEmpty()) { p.textSize = 10 * d; p.alpha = 130; c.drawText(k.hint, r.right - 8 * d, r.top + 13 * d, p) }
      } else icon(c, k.code, r.centerX(), r.centerY(), text)
      c.restore()
    }
    c.restore()
    if (swiping) {
      p.style = Paint.Style.STROKE; p.strokeWidth = 7 * d; p.color = accent; p.alpha = 180
      p.setShadowLayer(12 * d, 0f, 0f, accent)
      c.drawPath(line, p); p.clearShadowLayer(); p.style = Paint.Style.FILL; p.alpha = 255
    }
    val f = ease(flash, 500f)
    if (f < 1f) { p.color = accent; p.alpha = (110 * (1 - f)).toInt(); c.drawCircle(w / 2, h, w * f, p); p.alpha = 255 }
    val style = prefs.getInt("effect", 1)
    fx.removeAll { now() - it.third > 450 }
    if (style > 0) fx.forEach { (x, y, at) ->
      val a = (now() - at) / 450f
      p.color = accent; p.alpha = (200 * (1 - a)).toInt()
      if (style == 1) { p.style = Paint.Style.STROKE; p.strokeWidth = 3 * d; c.drawCircle(x, y, 44 * d * a, p) }
      else for (i in 0..6) c.drawCircle(x + cos(i * .9) .toFloat() * 46 * d * a, y + sin(i * .9).toFloat() * 46 * d * a, 4 * d * (1 - a), p)
      p.style = Paint.Style.FILL; p.alpha = 255
    }
    down?.let { k ->
      if (prefs.getBoolean("popup", true) && !swiping && k.code.length == 1 && k.code != " " && k.r.top > 0) {
        val b = RectF(k.r.left - 9 * d, maxOf(0f, k.r.top - 58 * d), k.r.right + 9 * d, k.r.top - 3 * d)
        glass(c, b, true, t, 18 * d)
        p.color = Color.WHITE; p.textSize = 29 * d
        c.drawText(if (mode == 0 && shift > 0) k.code.uppercase() else k.code, b.centerX(), b.centerY() + 10 * d, p)
      }
    }
    if (now() - anim < 450 || now() - flash < 520 || fx.isNotEmpty() || lifted.values.any { now() - it < 240 }) postInvalidateOnAnimation()
    else postInvalidateDelayed(40)
  }

  // Hand-drawn line icons on a 24x24 grid
  private fun icon(c: Canvas, name: String, x: Float, y: Float, color: Int) {
    c.save(); c.translate(x - 11 * d, y - 11 * d); c.scale(d * .92f, d * .92f)
    p.style = Paint.Style.STROKE; p.strokeWidth = 2f; p.strokeCap = Paint.Cap.ROUND; p.strokeJoin = Paint.Join.ROUND; p.color = color
    val path = Path()
    fun line(vararg v: Int) { path.moveTo(v[0].toFloat(), v[1].toFloat()); for (i in 2 until v.size step 2) path.lineTo(v[i].toFloat(), v[i + 1].toFloat()) }
    when (name) {
      "emoji" -> { path.addCircle(12f, 12f, 10f, Path.Direction.CW); path.addArc(7f, 8f, 17f, 18f, 20f, 140f); line(9, 9, 9, 10); line(15, 9, 15, 10) }
      "theme" -> { path.addCircle(12f, 12f, 10f, Path.Direction.CW); line(12, 2, 12, 22); line(12, 7, 20, 7); line(12, 12, 22, 12); line(12, 17, 20, 17) }
      "globe" -> { path.addCircle(12f, 12f, 10f, Path.Direction.CW); path.addOval(7f, 2f, 17f, 22f, Path.Direction.CW); line(2, 12, 22, 12) }
      "edit" -> { line(9, 3, 15, 3); line(12, 3, 12, 21); line(9, 21, 15, 21); line(6, 8, 2, 12, 6, 16); line(18, 8, 22, 12, 18, 16) }
      "mic" -> { path.addRoundRect(9f, 2f, 15f, 14f, 3f, 3f, Path.Direction.CW); path.addArc(5f, 4f, 19f, 18f, 0f, 180f); line(12, 18, 12, 22) }
      "clip" -> { path.addRoundRect(5f, 4f, 19f, 22f, 2f, 2f, Path.Direction.CW); line(9, 4, 9, 2, 15, 2, 15, 4); line(9, 11, 15, 11); line(9, 16, 15, 16) }
      "left" -> line(15, 5, 8, 12, 15, 19)
      "right" -> line(9, 5, 16, 12, 9, 19)
      "settings" -> { line(3, 6, 21, 6); line(3, 12, 21, 12); line(3, 18, 21, 18); path.addCircle(9f, 6f, 2f, Path.Direction.CW); path.addCircle(16f, 12f, 2f, Path.Direction.CW); path.addCircle(8f, 18f, 2f, Path.Direction.CW) }
      "hide" -> line(5, 9, 12, 16, 19, 9)
      "shift" -> { line(12, 3, 21, 12, 16, 12, 16, 20, 8, 20, 8, 12, 3, 12, 12, 3); if (shift == 2) line(8, 23, 16, 23) }
      "del" -> { line(8, 5, 22, 5, 22, 19, 8, 19, 2, 12, 8, 5); line(11, 9, 17, 15); line(17, 9, 11, 15) }
      "enter" -> { line(20, 5, 20, 13, 5, 13); line(9, 9, 5, 13, 9, 17) }
    }
    c.drawPath(path, p); c.restore(); p.style = Paint.Style.FILL
  }

  private val repeat = object : Runnable {
    override fun run() { used = true; ime.delete(); postDelayed(this, 55) }
  }
  private val hold = Runnable {
    val k = down ?: return@Runnable
    if (k.hint.isNotEmpty()) { used = true; ime.type(k.hint); performHapticFeedback(HapticFeedbackConstants.LONG_PRESS) }
    else if (k.code == " ") { used = true; ime.getSystemService(InputMethodManager::class.java).showInputMethodPicker() }
  }

  private fun feedback() {
    if (prefs.getBoolean("vibe", true)) performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
    if (prefs.getBoolean("sound", false)) ime.getSystemService(AudioManager::class.java).playSoundEffect(AudioManager.FX_KEYPRESS_STANDARD)
  }

  override fun onTouchEvent(e: MotionEvent): Boolean {
    val i = e.actionIndex
    when (e.actionMasked) {
      MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> {
        if (pointer != -1) release(true)
        pointer = e.getPointerId(i)
        startX = e.getX(i); startY = e.getY(i); lastX = startX; lastY = startY; used = false
        swiping = false; line.reset(); line.moveTo(startX, startY)
        down = keys.firstOrNull { it.r.contains(startX, startY) || (it.r.top > 0 && RectF(it.r).apply { inset(-2.5f * d, -4 * d) }.contains(startX, startY)) }
        if (down != null) { feedback(); fx.add(Triple(startX, startY, now())) }
        if (down?.code == "del") postDelayed(repeat, 400) else postDelayed(hold, prefs.getInt("hold", 350).toLong())
        invalidate()
      }
      MotionEvent.ACTION_MOVE -> {
        val n = e.findPointerIndex(pointer); if (n < 0) return true
        val x = e.getX(n); val y = e.getY(n)
        val first = down?.code ?: ""
        if (mode == 0 && first.length == 1 && first[0].isLetter() && prefs.getBoolean("swipe", true)) {
          line.lineTo(x, y)
          val over = keys.firstOrNull { it.r.contains(x, y) && it.code.length == 1 && it.code[0].isLetter() }?.code
          if (!swiping && over != null && over != first && abs(x - startX) + abs(y - startY) > 30 * d) {
            swiping = true; trail = first; removeCallbacks(hold)
          }
          if (swiping) { if (over != null && !trail.endsWith(over)) trail += over; invalidate() }
        }
        if (down?.code == " " && abs(x - lastX) > 14 * d) {
          ime.press(if (x > lastX) KeyEvent.KEYCODE_DPAD_RIGHT else KeyEvent.KEYCODE_DPAD_LEFT)
          lastX = x; used = true; removeCallbacks(hold)
        } else if (mode == 3 && startY in 48 * d..gridEnd()) {
          if (abs(y - startY) > 8 * d) used = true
          if (used) {
            val max = maxOf(0f, ((list().size + 7) / 8) * (width / 8f) - (gridEnd() - 48 * d))
            scroll = (scroll + lastY - y).coerceIn(0f, max); lastY = y; invalidate()
          }
        }
      }
      MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP -> if (e.getPointerId(i) == pointer) release(true)
      MotionEvent.ACTION_CANCEL -> release(false)
    }
    return true
  }

  private fun release(commit: Boolean) {
    removeCallbacks(repeat); removeCallbacks(hold)
    val k = down; down = null; pointer = -1
    if (k != null) lifted[k.code] = now()
    if (commit && swiping) {
      Words.swipe(trail)?.let { ime.swiped(it, shift > 0) }
    } else if (commit && !used) {
      if (k != null) act(k.code)
      else if (mode == 3 && startY in 48 * d..gridEnd()) {
        val cell = width / 8f
        val n = ((startY - 48 * d + scroll) / cell).toInt() * 8 + (startX / cell).toInt()
        list().getOrNull(n)?.let { em ->
          ime.type(em); feedback()
          val old = prefs.getString("recent", "")!!.split(" ").filter { it.isNotEmpty() && it != em }
          prefs.edit().putString("recent", (listOf(em) + old).take(32).joinToString(" ")).apply()
        }
      }
    }
    swiping = false
    invalidate()
  }

  private fun go(m: Int) { anim = now(); mode = m; scroll = 0f; layoutKeys() }

  private fun act(code: String) {
    if (code.startsWith("clip:")) { clips().getOrNull(code.drop(5).toInt())?.let { ime.type(it); flash = now() }; go(0); return }
    if (code.startsWith("e:")) { ime.edit(code.drop(2)); return }
    if (code.startsWith("sug:")) { ime.pick(code.drop(4)); return }
    if (code.startsWith("tab:")) { tab = tabs.indexOf(code.drop(4)); scroll = 0f; return }
    when (code) {
      "emoji" -> go(3)
      "edit" -> go(5)
      "globe" -> nextLang()
      "abc" -> go(0)
      "sym" -> go(1)
      "more" -> go(2)
      "del" -> ime.delete()
      "enter" -> ime.enter()
      "clip" -> go(4)
      "clear" -> { prefs.edit().remove("clips").apply(); go(4) }
      "mic" -> ime.voice()
      "left" -> ime.press(KeyEvent.KEYCODE_DPAD_LEFT)
      "right" -> ime.press(KeyEvent.KEYCODE_DPAD_RIGHT)
      "hide" -> ime.hide()
      "theme" -> { theme = (theme + 1) % themes.size; prefs.edit().putInt("theme", theme).apply() }
      "settings" -> ime.startActivity(Intent(ime, Setup::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
      "shift" -> {
        val now = System.currentTimeMillis()
        shift = if (now - lastShift < 300) 2 else if (shift == 0) 1 else 0
        lastShift = now; layoutKeys()
      }
      else -> {
        val out = if (mode == 0 && shift > 0) code.uppercase() else code
        if (shift == 1) { shift = 0; layoutKeys() }
        ime.type(out)
      }
    }
  }
}
''')
w(J+'Words.kt', r'''
package com.akhil.ashboard
import android.content.Context
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.math.ln

object Words {
  @Volatile private var list: List<String> = emptyList()
  @Volatile private var set: Set<String> = emptySet()
  @Volatile var lang = ""
  fun load(c: Context, code: String) {
    if (code == lang) return
    lang = code; list = emptyList(); set = emptySet()
    thread {
      val all = runCatching { c.assets.open("words_$code.txt").bufferedReader().readLines() }.getOrDefault(emptyList())
      if (code == lang) { set = all.toHashSet(); list = all }
    }
  }
  fun suggest(w: String): List<String> {
    val l = w.lowercase()
    val out = list.asSequence().filter { it.startsWith(l) && it != l }.take(2).toList()
    return (listOf(l) + out + listOfNotNull(fix(l))).distinct().take(3).map { match(w, it) }
  }
  fun fix(w: String): String? {
    val l = w.lowercase()
    if (l == "i" && lang == "en") return "I"
    if (l.length < 3 || l in set) return null
    return list.firstOrNull { near(l, it) }?.let { match(w, it) }
  }
  private fun match(typed: String, w: String) = if (typed.first().isUpperCase()) w.replaceFirstChar { it.uppercase() } else w
  private fun near(a: String, b: String): Boolean {
    if (abs(a.length - b.length) > 1) return false
    var i = 0
    while (i < a.length && i < b.length && a[i] == b[i]) i++
    if (a.length > b.length) return a.substring(i + 1) == b.substring(i)
    if (a.length < b.length) return a.substring(i) == b.substring(i + 1)
    if (i == a.length) return false
    if (a.substring(i + 1) == b.substring(i + 1)) return true
    return i + 1 < a.length && a[i] == b[i + 1] && a[i + 1] == b[i] && a.substring(i + 2) == b.substring(i + 2)
  }
  fun swipe(path: String): String? {
    var best: String? = null
    var top = -1e9
    list.forEachIndexed { rank, w ->
      if (w.length > 1 && w.first() == path.first() && w.last() == path.last()) {
        var at = 0
        var prev = ' '
        var n = 0
        for (ch in w) {
          if (ch == prev) continue
          at = path.indexOf(ch, at)
          if (at < 0) return@forEachIndexed
          prev = ch; n++
        }
        val score = n * 2.0 - ln(rank + 1.0)
        if (score > top) { top = score; best = w }
      }
    }
    return best
  }
}
''')

import urllib.request, unicodedata
L = []
def add(code, name, rows, shifted=''):
    L.append('|'.join([code, name] + rows.split() + shifted.split()))
for item in 'en:English es:Español:ñ pt:Português:ç it:Italiano nl:Nederlands sv:Svenska:åöä no:Norsk:åøæ da:Dansk:åæø fi:Suomi:åöä is:Íslenska:ðæöþ pl:Polski:łąę cs:Čeština:ěšč sk:Slovenčina:ľšč hu:Magyar:éáő ro:Română:ăîâ hr:Hrvatski:čćž sl:Slovenščina:čšž et:Eesti:õäö lv:Latviešu:āēī lt:Lietuvių:ąčę sq:Shqip:ëç tr:Türkçe:ğüş az:Azərbaycan:əöğ uz:Oʻzbek id:Indonesia ms:Melayu tl:Filipino:ñ vi:TiếngViệt:ăâđêôơư sw:Kiswahili zu:isiZulu xh:isiXhosa so:Soomaali ha:Hausa:ɓɗƙ yo:Yorùbá:ẹọṣ ig:Igbo:ịọụ af:Afrikaans:êë ca:Català:ç eu:Euskara:ñ gl:Galego:ñ ga:Gaeilge:áéí cy:Cymraeg:ŵŷ mt:Malti:ħġż lb:Lëtzebuergesch:ëé eo:Esperanto:ĉĝŭ jv:Jawa su:Sunda rw:Kinyarwanda mg:Malagasy mi:Māori:āēō br:Brezhoneg:ñ'.split():
    a = item.split(':')
    add(a[0], a[1], 'qwertyuiop asdfghjkl' + (a[2] if len(a) > 2 else '') + ' zxcvbnm')
add('fr', 'Français', 'azertyuiop qsdfghjklm wxcvbné')
add('de', 'Deutsch', 'qwertzuiopü asdfghjklöä yxcvbnmß')
for c, n in [('ru', 'Русский'), ('be', 'Беларуская'), ('bg', 'Български'), ('kk', 'Қазақ'), ('ky', 'Кыргыз')]:
    add(c, n, 'йцукенгшщзх фывапролджэ ячсмитьбю')
add('uk', 'Українська', 'йцукенгшщзх фівапролджє ячсмитьбю')
add('sr', 'Српски', 'љњертзуиопш асдфгхјклчћ џцвбнмђж')
add('mk', 'Македонски', 'љњертѕуиопш асдфгхјклчќ зџцвбнмѓж')
add('mn', 'Монгол', 'фцужэнгшүзк йыбөахролдп ячёсмитьвю')
add('el', 'Ελληνικά', 'ςερτυθιοπ ασδφγηξκλ ζχψωβνμ')
add('he', 'עברית', 'קראטוןםפ שדגכעיחלךף זסבהנמצתץ')
add('ar', 'العربية', 'ضصثقفغعهخحجد شسيبلاتنمكط ئءؤرىةوزظذ')
add('fa', 'فارسی', 'ضصثقفغعهخحجچ شسیبلاتنمکگ ظطزرذدپوژ')
add('ur', 'اردو', 'قوعرتےءیہپ اسدفگحجکل زشچطبنمٹڈڑ')
add('hy', 'Հայերեն', 'էթփձջւևրչճ ասդֆգհյկլխծ զղցվբնմշպ', 'ժռեըտքոիօ՞ ուիյաավհկլ զղցվբնմշպ')
add('ka', 'ქართული', 'ქწერტყუიოპ ასდფგჰჯკლ ზხცვბნმ', 'ჭღთ შძჩ ჟ')
add('th', 'ไทย', 'กขคงจฉชซญดตถ ทธนบปผฝพฟภมย รลวศษสหอฮ', 'ะัาำิีึืุู เแโใไ่้๊๋ ์ๆฯฤ')
add('ja', 'ひらがな', 'あいうえおかきくけこ さしすせそたちつてと なにぬねのはひふへほ', 'まみむめもやゆよらり るれろわをんっゃゅょ がぎぐげござじずぜぞ')
# InScript layout, shifted by Unicode block; unassigned code points are dropped
base = ['ौैाीूबहगदजड', 'ोे्िुपरकतचट', 'ंमनवलसय़', 'औऐआईऊभङघधझढ', 'ओएअइउफऱखथछठ', 'ँणऴळशष']
def script(offset, extra=''):
    rows = [''.join(chr(ord(c) + offset) for c in r if unicodedata.name(chr(ord(c) + offset), '')) for r in base]
    rows[2] += extra
    return ' '.join(rows[:3]), ' '.join(rows[3:])
for c, n, o, x in [('hi','हिन्दी',0,''), ('mr','मराठी',0,''), ('ne','नेपाली',0,''), ('bn','বাংলা',0x80,'ৎ'), ('as','অসমীয়া',0x80,'ৰৱৎ'), ('pa','ਪੰਜਾਬੀ',0x100,''), ('gu','ગુજરાતી',0x180,''), ('or','ଓଡ଼ିଆ',0x200,''), ('ta','தமிழ்',0x280,''), ('te','తెలుగు',0x300,''), ('kn','ಕನ್ನಡ',0x380,''), ('ml','മലയാളം',0x400,'')]:
    add(c, n, *script(o, x))
w('app/src/main/assets/langs.txt', '\n'.join(L))
for row in L:
    code = row.split('|')[0]
    try:
        url = 'https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/%s/%s_50k.txt' % (code, code)
        raw = urllib.request.urlopen(url, timeout=20).read().decode('utf-8')
        words = [l.split()[0] for l in raw.splitlines() if l.strip()]
        words = [x for x in words if all(unicodedata.category(ch)[0] in 'LM' for ch in x)]
        w('app/src/main/assets/words_%s.txt' % code, '\n'.join(words[:30000]))
    except Exception:
        print('No dictionary for', code)
assert all(len(r.split('|')) in (5, 8) for r in L)
print(len(L), 'languages')
print('Ashboard source ready')
