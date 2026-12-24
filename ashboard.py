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
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="48dp" android:height="48dp" android:viewportWidth="48" android:viewportHeight="48">
  <path android:fillColor="#121428" android:pathData="M24,2a22,22 0,1 0,0.1 0z"/>
  <path android:strokeColor="#7C6CFF" android:strokeWidth="4" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M14,34L24,12L34,34M18,27H30"/>
</vector>
''')

J = 'app/src/main/java/com/akhil/ashboard/'
w(J+'Setup.kt', r'''
package com.akhil.ashboard
import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.view.inputmethod.InputMethodManager
import android.widget.*

class Setup : Activity() {
  override fun onCreate(b: Bundle?) {
    super.onCreate(b)
    val p = getSharedPreferences("ash", MODE_PRIVATE)
    val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(48, 120, 48, 48) }
    fun button(t: String, f: (Button) -> Unit) = Button(this).also { v ->
      v.text = t; v.isAllCaps = false; v.setOnClickListener { f(v) }; box.addView(v)
    }
    box.addView(TextView(this).apply { text = "Ashboard"; textSize = 36f })
    box.addView(TextView(this).apply { text = "Private by design: no internet permission." })
    button("1. Enable Ashboard") { startActivity(Intent(Settings.ACTION_INPUT_METHOD_SETTINGS)) }
    button("2. Switch keyboard") { getSystemService(InputMethodManager::class.java).showInputMethodPicker() }
    fun toggle(key: String, name: String, def: Boolean) {
      fun label() = "$name: ${if (p.getBoolean(key, def)) "On" else "Off"}"
      button(label()) { p.edit().putBoolean(key, !p.getBoolean(key, def)).apply(); it.text = label() }
    }
    toggle("vibe", "Vibration", true)
    toggle("sound", "Key sound", false)
    toggle("auto", "Autocorrect", true)
    box.addView(EditText(this).apply { hint = "Type here to test" })
    setContentView(box)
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
  override fun onCreateInputView(): View { Words.load(this); return Board(this).also { board = it } }
  override fun onStartInputView(info: EditorInfo?, restarting: Boolean) {
    super.onStartInputView(info, restarting)
    val number = (info?.inputType ?: 0) and 15 in 2..4
    undo = null
    board?.start(if (number) 1 else 0)
    caps()
  }
  override fun onUpdateSelection(a: Int, b: Int, c: Int, d: Int, e: Int, f: Int) {
    super.onUpdateSelection(a, b, c, d, e, f); caps()
    board?.suggest(if (smart() && word().isNotEmpty()) Words.suggest(word()) else emptyList())
  }
  private fun caps() {
    val type = currentInputEditorInfo?.inputType ?: return
    board?.autoShift((currentInputConnection?.getCursorCapsMode(type) ?: 0) != 0)
  }
  private fun smart(): Boolean {
    val t = currentInputEditorInfo?.inputType ?: return false
    return t and 15 == 1 && t and 0xff0 !in listOf(0x10, 0x20, 0x80, 0x90, 0xd0, 0xe0)
  }
  private fun before(n: Int) = currentInputConnection?.getTextBeforeCursor(n, 0)?.toString() ?: ""
  private fun word() = before(32).takeLastWhile { it.isLetter() }
  fun type(s: String) {
    undo = null
    val w = word()
    if (s in listOf(" ", ".", ",") && w.isNotEmpty() && smart() && getSharedPreferences("ash", MODE_PRIVATE).getBoolean("auto", true)) {
      Words.fix(w)?.let { currentInputConnection?.deleteSurroundingText(w.length, 0); currentInputConnection?.commitText(it + s, 1); undo = w to it + s; return }
    }
    currentInputConnection?.commitText(s, 1)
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
  fun paste() {
    val clip = getSystemService(ClipboardManager::class.java).primaryClip ?: return
    if (clip.itemCount > 0) type(clip.getItemAt(0).coerceToText(this).toString())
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
import android.view.inputmethod.InputMethodManager
import kotlin.math.abs

class Theme(val top: String, val bottom: String, val key: String, val text: String, val accent: String)
class Key(val code: String, val r: RectF, val hint: String = "")

class Board(private val ime: Ime) : View(ime) {
  private val themes = listOf(
    Theme("#171a35", "#0b0c18", "#2a2e52", "#ffffff", "#7c6cff"),
    Theme("#0d3b3f", "#1a1440", "#285a66", "#eafffb", "#35e0b0"),
    Theme("#4a1942", "#1f0f2e", "#70305c", "#fff1ea", "#ff7a59"),
    Theme("#000000", "#000000", "#1c1c1e", "#ffffff", "#0a84ff"),
    Theme("#f4f6fb", "#dfe3ee", "#ffffff", "#17181c", "#4a5cff"))
  private val prefs = ime.getSharedPreferences("ash", Context.MODE_PRIVATE)
  private var theme = prefs.getInt("theme", 0)
  private val d = resources.displayMetrics.density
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

  fun start(m: Int) { mode = m; theme = prefs.getInt("theme", 0); layoutKeys() }
  fun autoShift(on: Boolean) { if (shift != 2) { shift = if (on) 1 else 0; invalidate() } }

  override fun onMeasure(w: Int, h: Int) = setMeasuredDimension(MeasureSpec.getSize(w), (272 * d).toInt())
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
    val y = 48 * d; val h = 54 * d
    val bar = if (mode == 3) tabs.map { "tab:$it" } else if (mode == 0 && sugs.isNotEmpty()) sugs.map { "sug:$it" } else listOf("emoji", "theme", "paste", "left", "right", "settings", "hide")
    val bw = width.toFloat() / bar.size
    bar.forEachIndexed { i, c -> keys.add(Key(c, RectF(i * bw, 0f, (i + 1) * bw, 46 * d))) }
    if (mode == 3) {
      row(y + 3 * h, listOf("abc", " ", "del"), listOf(2f, 6f, 2f))
    } else {
      if (mode == 0) {
        chars(y, "qwertyuiop", "1234567890")
        chars(y + h, "asdfghjkl", "@#$&*-+()", width * .045f)
      } else {
        chars(y, if (mode == 1) "1234567890" else "~`|•√π÷×¶∆")
        chars(y + h, if (mode == 1) "@#₹_&-+()/" else "£€$¢^°={}\\")
      }
      val third = when (mode) { 0 -> "zxcvbnm"; 1 -> "*\"':;!?"; else -> "%©®™✓[]" }
      val first = when (mode) { 0 -> "shift"; 1 -> "more"; else -> "sym" }
      row(y + 2 * h, listOf(first) + third.map { it.toString() } + "del", listOf(1.5f) + List(7) { 1f } + 1.5f)
      row(y + 3 * h, listOf(if (mode == 0) "sym" else "abc", ",", "emoji", " ", ".", "enter"), listOf(1.5f, 1f, 1f, 4.5f, 1f, 1.5f))
    }
    invalidate()
  }

  private fun list(): List<String> =
    if (tab == 0) prefs.getString("recent", "")!!.split(" ").filter { it.isNotEmpty() } else emoji[tab - 1]

  override fun onDraw(c: Canvas) {
    val t = themes[theme]
    val text = Color.parseColor(t.text); val accent = Color.parseColor(t.accent)
    p.style = Paint.Style.FILL
    p.shader = LinearGradient(0f, 0f, 0f, height.toFloat(), Color.parseColor(t.top), Color.parseColor(t.bottom), Shader.TileMode.CLAMP)
    c.drawRect(0f, 0f, width.toFloat(), height.toFloat(), p)
    p.shader = null
    p.textAlign = Paint.Align.CENTER
    if (mode == 3) {
      val cell = width / 8f
      c.save(); c.clipRect(0f, 48 * d, width.toFloat(), 210 * d)
      p.textSize = 27 * d; p.color = text
      list().forEachIndexed { i, e -> c.drawText(e, (i % 8 + .5f) * cell, 48 * d + (i / 8) * cell - scroll + cell * .7f, p) }
      c.restore()
    }
    for (k in keys) {
      val r = k.r
      val toolbar = r.top == 0f
      if (!toolbar) {
        p.color = if (k === down || k.code == "enter" || (k.code == "shift" && shift > 0)) accent else Color.parseColor(t.key)
        c.drawRoundRect(r, 9 * d, 9 * d, p)
      }
      val label = when {
        k.code.startsWith("tab:") || k.code.startsWith("sug:") -> k.code.drop(4)
        k.code == "sym" -> "?123"
        k.code == "abc" -> "ABC"
        k.code == "more" -> "=\\<"
        k.code == " " -> "Ashboard"
        k.code.length == 1 -> if (mode == 0 && shift > 0) k.code.uppercase() else k.code
        else -> null
      }
      if (label != null) {
        p.style = Paint.Style.FILL
        p.color = if (toolbar && tabs.indexOf(label) == tab) accent else text
        p.textSize = (if (toolbar) 12 else if (label.length > 1) 14 else 22) * d
        c.drawText(label, r.centerX(), r.centerY() + p.textSize * .35f, p)
        if (k.hint.isNotEmpty()) { p.textSize = 10 * d; p.alpha = 140; c.drawText(k.hint, r.right - 7 * d, r.top + 12 * d, p) }
      } else icon(c, k.code, r.centerX(), r.centerY(), text)
    }
    if (swiping) {
      p.style = Paint.Style.STROKE; p.strokeWidth = 7 * d; p.color = accent; p.alpha = 180
      c.drawPath(line, p); p.style = Paint.Style.FILL; p.alpha = 255
    }
    down?.let { k ->
      if (!swiping && k.code.length == 1 && k.code != " " && k.r.top > 0) {
        val b = RectF(k.r.left - 8 * d, maxOf(0f, k.r.top - 56 * d), k.r.right + 8 * d, k.r.top - 4 * d)
        p.style = Paint.Style.FILL; p.color = accent; c.drawRoundRect(b, 12 * d, 12 * d, p)
        p.color = Color.WHITE; p.textSize = 28 * d
        c.drawText(if (mode == 0 && shift > 0) k.code.uppercase() else k.code, b.centerX(), b.centerY() + 10 * d, p)
      }
    }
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
      "paste" -> { path.addRoundRect(5f, 4f, 19f, 22f, 2f, 2f, Path.Direction.CW); line(9, 4, 9, 2, 15, 2, 15, 4); line(9, 11, 15, 11); line(9, 16, 15, 16) }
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
        if (down != null) feedback()
        if (down?.code == "del") postDelayed(repeat, 400) else postDelayed(hold, 380)
        invalidate()
      }
      MotionEvent.ACTION_MOVE -> {
        val n = e.findPointerIndex(pointer); if (n < 0) return true
        val x = e.getX(n); val y = e.getY(n)
        val first = down?.code ?: ""
        if (mode == 0 && first.length == 1 && first[0] in 'a'..'z') {
          line.lineTo(x, y)
          val over = keys.firstOrNull { it.r.contains(x, y) && it.code.length == 1 && it.code[0] in 'a'..'z' }?.code
          if (!swiping && over != null && over != first && abs(x - startX) + abs(y - startY) > 30 * d) {
            swiping = true; trail = first; removeCallbacks(hold)
          }
          if (swiping) { if (over != null && !trail.endsWith(over)) trail += over; invalidate() }
        }
        if (down?.code == " " && abs(x - lastX) > 14 * d) {
          ime.press(if (x > lastX) KeyEvent.KEYCODE_DPAD_RIGHT else KeyEvent.KEYCODE_DPAD_LEFT)
          lastX = x; used = true; removeCallbacks(hold)
        } else if (mode == 3 && startY in 48 * d..210 * d) {
          if (abs(y - startY) > 8 * d) used = true
          if (used) {
            val max = maxOf(0f, ((list().size + 7) / 8) * (width / 8f) - 162 * d)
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
    if (commit && swiping) {
      Words.swipe(trail)?.let { ime.swiped(it, shift > 0) }
    } else if (commit && !used) {
      if (k != null) act(k.code)
      else if (mode == 3 && startY in 48 * d..210 * d) {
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

  private fun go(m: Int) { mode = m; scroll = 0f; layoutKeys() }

  private fun act(code: String) {
    if (code.startsWith("sug:")) { ime.pick(code.drop(4)); return }
    if (code.startsWith("tab:")) { tab = tabs.indexOf(code.drop(4)); scroll = 0f; return }
    when (code) {
      "emoji" -> go(3)
      "abc" -> go(0)
      "sym" -> go(1)
      "more" -> go(2)
      "del" -> ime.delete()
      "enter" -> ime.enter()
      "paste" -> ime.paste()
      "left" -> ime.press(KeyEvent.KEYCODE_DPAD_LEFT)
      "right" -> ime.press(KeyEvent.KEYCODE_DPAD_RIGHT)
      "hide" -> ime.hide()
      "theme" -> { theme = (theme + 1) % themes.size; prefs.edit().putInt("theme", theme).apply() }
      "settings" -> ime.startActivity(Intent(ime, Setup::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
      "shift" -> {
        val now = System.currentTimeMillis()
        shift = if (now - lastShift < 300) 2 else if (shift == 0) 1 else 0
        lastShift = now
      }
      else -> {
        val out = if (mode == 0 && shift > 0) code.uppercase() else code
        if (shift == 1) shift = 0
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
  fun load(c: Context) {
    if (list.isEmpty()) thread {
      val all = c.assets.open("words.txt").bufferedReader().readLines()
      set = all.toHashSet(); list = all
    }
  }
  fun suggest(w: String): List<String> {
    val l = w.lowercase()
    val out = list.asSequence().filter { it.startsWith(l) && it != l }.take(2).toList()
    return (listOf(l) + out + listOfNotNull(fix(l))).distinct().take(3).map { match(w, it) }
  }
  fun fix(w: String): String? {
    val l = w.lowercase()
    if (l == "i") return "I"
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

import urllib.request
url = 'https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/en/en_50k.txt'
raw = urllib.request.urlopen(url, timeout=60).read().decode('utf-8')
words = [l.split()[0] for l in raw.splitlines() if l.strip()]
w('app/src/main/assets/words.txt', '\n'.join(x for x in words if x.isascii() and x.isalpha()))
print('Ashboard source ready')
