// Modified by the independent DSH project. See MODIFICATIONS.md.
package io.github.jackwener.dsh.core.update

import android.content.Context
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.content.pm.Signature
import java.io.File
import java.security.MessageDigest

/**
 * Signing certificates of a package as SHA-256 hex: [current] signs the APK (several only for a
 * multi-signer APK); [history] is the v3 rotation lineage, oldest first (just [current] without rotation).
 */
data class Signers(val current: Set<String>, val history: List<String>) {
    companion object {
        fun of(info: PackageInfo): Signers? {
            val s = info.signingInfo ?: return null
            val current = s.apkContentsSigners?.map(::sha256)?.toSet()?.takeIf { it.isNotEmpty() } ?: return null
            return Signers(current, s.signingCertificateHistory?.map(::sha256).orEmpty())
        }

        fun sha256(sig: Signature): String = MessageDigest.getInstance("SHA-256").digest(sig.toByteArray()).joinToString("") { "%02x".format(it) }
    }
}

/** Why a downloaded APK is refused ([ApkCheck.verdict]); null fields mean "could not be read". */
sealed interface ApkProblem {
    data object Unreadable : ApkProblem
    data class OtherPackage(val packageName: String) : ApkProblem
    data class NotNewer(val versionCode: Long, val installed: Long) : ApkProblem
    /** Not the manifest's version (a mirror served another release under the same name). */
    data class WrongVersion(val versionCode: Long, val expected: Long) : ApkProblem
    data object OtherSigner : ApkProblem
}

object ApkCheck {
    /** Stable releases require the same current signer set. Rotation is not enrolled. */
    fun sameSigner(installed: Signers, apk: Signers): Boolean =
        installed.current.isNotEmpty() && installed.current == apk.current

    /** Pure part of [check]: what is wrong with an APK read as ([pkg], [code], [signers]); null = fine. */
    fun verdict(pkg: String?, code: Long?, signers: Signers?, ownPackage: String, installedCode: Long, expectedCode: Long, installed: Signers): ApkProblem? = when {
        pkg == null || code == null || signers == null -> ApkProblem.Unreadable
        pkg != ownPackage -> ApkProblem.OtherPackage(pkg)
        code <= installedCode -> ApkProblem.NotNewer(code, installedCode)
        code != expectedCode -> ApkProblem.WrongVersion(code, expectedCode)
        !sameSigner(installed, signers) -> ApkProblem.OtherSigner
        else -> null
    }

    /** The installed app's signers (minSdk 29, so GET_SIGNING_CERTIFICATES is always there). */
    fun installed(context: Context): Signers? = runCatching {
        Signers.of(context.packageManager.getPackageInfo(context.packageName, PackageManager.GET_SIGNING_CERTIFICATES))
    }.getOrNull()

    fun installedVersionCode(context: Context): Long = context.packageManager.getPackageInfo(context.packageName, 0).longVersionCode

    /** Reads [apk] with the package parser and checks it against the running app (and the manifest's [expectedCode]). */
    fun check(context: Context, apk: File, expectedCode: Long): ApkProblem? {
        val installed = installed(context) ?: return ApkProblem.Unreadable
        val pm = context.packageManager
        val info = runCatching { pm.getPackageArchiveInfo(apk.path, PackageManager.GET_SIGNING_CERTIFICATES) }.getOrNull()
        // Legacy signatures may identify the oldest certificate in a rotation lineage.
        // If Android cannot report the current APK signers, refuse this update.
        val signers = runCatching { info?.let(Signers::of) }.getOrNull()
        return verdict(info?.packageName, info?.longVersionCode, signers, context.packageName, installedVersionCode(context), expectedCode, installed)
    }

    /** Before downloading: the manifest's signer is the installed one (a self-built or debug install is not). */
    fun manifestSignerMatches(installed: Signers?, signerSha256: String): Boolean = installed != null &&
        installed.current == setOf(signerSha256)
}
