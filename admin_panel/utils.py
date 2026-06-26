from .models import AdminLogAktivitas


def catat_aktivitas(request, kategori, aktivitas,
                    keterangan='', objek_terkait=''):
    ip = request.META.get('REMOTE_ADDR')
    AdminLogAktivitas.objects.create(
        admin=request.user,
        kategori=kategori,
        aktivitas=aktivitas,
        keterangan=keterangan,
        objek_terkait=objek_terkait,
        ip_address=ip
    )
