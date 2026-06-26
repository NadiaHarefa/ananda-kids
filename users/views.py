from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import EditProfileForm
from .models import AlamatPengiriman


@login_required(login_url='login')
def edit_profile(request):
    """View untuk edit profil user."""
    if request.method == 'POST':
        form = EditProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil berhasil diperbarui!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Ada kesalahan dalam form. Silakan periksa kembali.')
    else:
        form = EditProfileForm(instance=request.user)
    
    context = {
        'form': form,
    }
    return render(request, 'pages/edit_profile.html', context)


@login_required(login_url='login')
def kelola_alamat(request):
    if request.method == 'POST':
        label_alamat = request.POST.get('label_alamat', 'Rumah').strip()
        nama_penerima = request.POST.get('nama_penerima', '').strip()
        no_telepon = request.POST.get('no_telepon', '').strip()
        detail_alamat = request.POST.get('detail_alamat', '').strip()
        kota_kabupaten = request.POST.get('kota_kabupaten', '').strip()
        provinsi = request.POST.get('provinsi', 'Jawa Tengah').strip()
        kode_pos = request.POST.get('kode_pos', '').strip()
        is_default = bool(request.POST.get('is_default'))

        if not nama_penerima or not no_telepon or not detail_alamat or not kota_kabupaten:
            messages.error(request, 'Lengkapi semua data alamat yang wajib diisi.')
            return redirect('kelola_alamat')

        alamat = AlamatPengiriman(
            user=request.user,
            label_alamat=label_alamat,
            nama_penerima=nama_penerima,
            no_telepon=no_telepon,
            detail_alamat=detail_alamat,
            kota_kabupaten=kota_kabupaten,
            provinsi=provinsi,
            kode_pos=kode_pos,
            is_default=is_default,
        )
        alamat.save()
        messages.success(request, 'Alamat pengiriman berhasil ditambahkan.')
        return redirect('checkout_payment')

    alamat_list = AlamatPengiriman.objects.filter(user=request.user).order_by('-is_default', '-created_at')
    return render(request, 'pages/kelola_alamat.html', {'alamat_list': alamat_list})


@login_required(login_url='login')
def hapus_alamat(request, id):
    if request.method != 'POST':
        return redirect('kelola_alamat')

    alamat = get_object_or_404(AlamatPengiriman, id=id, user=request.user)
    alamat.delete()
    messages.success(request, 'Alamat pengiriman berhasil dihapus.')
    return redirect('kelola_alamat')


@login_required(login_url='login')
def set_default_alamat(request, id):
    if request.method != 'POST':
        return redirect('kelola_alamat')

    alamat = get_object_or_404(AlamatPengiriman, id=id, user=request.user)
    alamat.is_default = True
    alamat.save()
    messages.success(request, 'Alamat default berhasil diperbarui.')
    return redirect('kelola_alamat')

